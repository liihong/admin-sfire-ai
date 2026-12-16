import axios, { AxiosInstance, AxiosError, AxiosRequestConfig, InternalAxiosRequestConfig, AxiosResponse } from "axios";
import { showFullScreenLoading, tryHideFullScreenLoading } from "@/components/Loading/fullScreen";
import { LOGIN_URL, MP_LOGIN_URL } from "@/config";
import { ElMessage } from "element-plus";
import { ResultData } from "@/api/interface";
import { ResultEnum } from "@/enums/httpEnum";
import { checkStatus } from "./helper/checkStatus";
import { AxiosCanceler } from "./helper/axiosCancel";
import { useUserStore } from "@/stores/modules/user";
import { useMPUserStore } from "@/stores/modules/miniprogramUser";
import router from "@/routers";

export interface CustomAxiosRequestConfig extends InternalAxiosRequestConfig {
  loading?: boolean;
  cancel?: boolean;
}

const config = {
  // 默认地址请求地址，可在 .env.** 文件中修改
  baseURL: import.meta.env.VITE_API_URL as string,
  // 设置超时时间
  timeout: ResultEnum.TIMEOUT as number,
  // 跨域时候允许携带凭证（已关闭，避免 CORS 凭证泄露风险）
  // withCredentials: true
};

const axiosCanceler = new AxiosCanceler();

// Token刷新相关变量
let isRefreshing = false;
let refreshSubscribers: ((token: string) => void)[] = [];

// 订阅token刷新完成
function subscribeTokenRefresh(cb: (token: string) => void) {
  refreshSubscribers.push(cb);
}

// 通知所有订阅者token已刷新
function onTokenRefreshed(token: string) {
  refreshSubscribers.forEach(cb => cb(token));
  refreshSubscribers = [];
}

class RequestHttp {
  service: AxiosInstance;
  public constructor(config: AxiosRequestConfig) {
    // instantiation
    this.service = axios.create(config);

    /**
     * @description 请求拦截器
     * 客户端发送请求 -> [请求拦截器] -> 服务器
     * token校验(JWT) : 接受服务器返回的 token,存储到 vuex/pinia/本地储存当中
     */
    this.service.interceptors.request.use(
      async (config: CustomAxiosRequestConfig) => {
        const userStore = useUserStore();
        const mpUserStore = useMPUserStore();

        // 判断是Admin还是Client请求（支持v1和v2版本）
        const isClientRequest = config.url && (config.url.includes("/v1/client") || config.url.includes("/v2/client"));
        const store = isClientRequest ? mpUserStore : userStore;

        // 排除 refresh 接口，避免死锁（refresh 请求本身不需要触发 token 刷新逻辑）
        const isRefreshRequest = config.url && config.url.includes("/auth/refresh");

        // Token自动刷新逻辑（refresh 接口不参与，否则会死锁）
        if (!isRefreshRequest && store && store.isTokenExpiringSoon && store.isTokenExpiringSoon() && store.refreshToken) {
          if (!isRefreshing) {
            isRefreshing = true;
            try {
              const success = await store.refreshToken();
              if (!success) {
                // 刷新失败，清除token并跳转登录
                store.resetUser();
                router.replace(isClientRequest ? MP_LOGIN_URL : LOGIN_URL);
                return Promise.reject("Token刷新失败");
              }
            } catch (error) {
              // 刷新异常，清除token并跳转登录
              store.resetUser();
              router.replace(isClientRequest ? MP_LOGIN_URL : LOGIN_URL);
              return Promise.reject("Token刷新异常");
            } finally {
              isRefreshing = false;
              // 通知所有订阅者token已刷新
              onTokenRefreshed(store.token);
            }
          } else {
            // 如果正在刷新，等待刷新完成
            return new Promise(resolve => {
              subscribeTokenRefresh(token => {
                if (config.headers) {
                  config.headers.Authorization = `Bearer ${token}`;
                }
                resolve(config);
              });
            });
          }
        }

        // 重复请求不需要取消，在 api 服务中通过指定的第三个参数: { cancel: false } 来控制
        if (config.cancel === undefined) config.cancel = true;
        config.cancel && axiosCanceler.addPending(config);
        // 当前请求不需要显示 loading，在 api 服务中通过指定的第三个参数: { loading: false } 来控制
        if (config.loading === undefined) config.loading = true;
        config.loading && showFullScreenLoading();

        // 根据请求 URL 判断使用哪个 store 的 token
        // refresh 接口使用 refreshToken 在 body 中，不需要 Authorization
        // 如果请求的是小程序接口（/v1/client 或 /v2/client），使用小程序用户 token
        // 否则使用 admin 用户 token
        let token = "";
        if (!isRefreshRequest) {
          if (config.url && (config.url.includes("/v1/client") || config.url.includes("/v2/client"))) {
            // 小程序/PC 客户端接口，使用客户端用户 token
            token = mpUserStore?.token || "";
          } else {
            // Admin 接口，使用 admin 用户 token
            token = userStore.token;
          }
        }

        // 设置 Authorization header（Bearer Token）
        if (token && config.headers) {
          config.headers.Authorization = `Bearer ${token}`;
          config.headers["X-My-Gate-Key"] = import.meta.env.VITE_GATE_KEY || ""
        }
        return config;
      },
      (error: AxiosError) => {
        return Promise.reject(error);
      }
    );

    /**
     * @description 响应拦截器
     *  服务器换返回信息 -> [拦截统一处理] -> 客户端JS获取到信息
     */
    this.service.interceptors.response.use(
      async (response: AxiosResponse & { config: CustomAxiosRequestConfig }) => {
        const { data, config } = response;

        const userStore = useUserStore();
        const mpUserStore = useMPUserStore();

        axiosCanceler.removePending(config);
        config.loading && tryHideFullScreenLoading();
        // 登录失效 (401)
        if (data.code == ResultEnum.OVERDUE) {
          const isClientRequest = config.url && (config.url.includes("/v1/client") || config.url.includes("/v2/client"));
          const isRefreshRequest = config.url && config.url.includes("/auth/refresh");
          const isRetryRequest = (config as CustomAxiosRequestConfig & { _retry?: boolean })._retry;
          const currentPath = router.currentRoute.value?.path || "";

          // 401 时先尝试用 refreshToken 刷新，刷新成功则重试原请求（refresh 接口本身不重试，避免死循环）
          // Admin 和 Client 都支持 token 刷新，避免操作中 token 过期直接退出
          const store = isClientRequest ? mpUserStore : userStore;
          if (!isRefreshRequest && !isRetryRequest && store?.refreshToken) {
            try {
              const success = await store.refreshToken();
              if (success) {
                (config as CustomAxiosRequestConfig & { _retry?: boolean })._retry = true;
                if (config.headers) {
                  config.headers.Authorization = `Bearer ${store.token}`;
                }
                return this.service.request(config);
              }
            } catch {
              // 刷新失败，继续走下面的登出逻辑
            }
          }

          // 刷新失败或没有 refreshToken：根据请求类型与当前路由，决定是否清除 token 并跳转
          // 关键：Admin 操作时不应因 Client 接口 401 而跳转到 Client 登录页，反之亦然
          if (isClientRequest) {
            // Client 接口 401：仅当当前在 Client 路由时才清除并跳转 Client 登录
            if (currentPath.startsWith("/mp")) {
              if (mpUserStore) mpUserStore.resetUser();
              router.replace(MP_LOGIN_URL);
              ElMessage.error(data.msg);
            } else {
              // 当前在 Admin 路由却收到 Client 接口 401（异常情况，如多 tab 或误调用），仅提示不跳转
              ElMessage.warning(data.msg || "客户端登录已失效，如需使用工作台请重新登录");
            }
          } else {
            // Admin 接口 401：仅当当前在 Admin 路由时才清除并跳转 Admin 登录
            if (!currentPath.startsWith("/mp")) {
              userStore.resetUser();
              router.replace(LOGIN_URL);
              ElMessage.error(data.msg);
            } else {
              ElMessage.warning(data.msg || "管理员登录已失效");
            }
          }
          return Promise.reject(data);
        }
        // 全局错误信息拦截（防止下载文件的时候返回数据流，没有 code 直接报错）
        if (data.code && data.code !== ResultEnum.SUCCESS) {
          ElMessage.error(data.msg);
          return Promise.reject(data);
        }
        // 成功请求（在页面上除非特殊情况，否则不用处理失败逻辑）
        return data;
      },
      async (error: AxiosError) => {
        const { response } = error;
        tryHideFullScreenLoading();
        // 请求超时 && 网络错误单独判断，没有 response
        if (error.message.indexOf("timeout") !== -1) ElMessage.error("请求超时！请您稍后重试");
        if (error.message.indexOf("Network Error") !== -1) ElMessage.error("网络错误！请您稍后重试");
        // 根据服务器响应的错误状态码，做不同的处理
        if (response) checkStatus(response.status);
        // 服务器结果都没有返回(可能服务器错误可能客户端断网)，断网处理:可以跳转到断网页面
        if (!window.navigator.onLine) router.replace("/500");
        return Promise.reject(error);
      }
    );
  }

  /**
   * @description 常用请求方法封装
   */
  get<T>(url: string, params?: object, _object = {}): Promise<ResultData<T>> {
    return this.service.get(url, { params, ..._object });
  }
  post<T>(url: string, params?: object | string, _object = {}): Promise<ResultData<T>> {
    return this.service.post(url, params, _object);
  }
  put<T>(url: string, params?: object, _object = {}): Promise<ResultData<T>> {
    return this.service.put(url, params, _object);
  }
  patch<T>(url: string, params?: object | string | null, _object = {}): Promise<ResultData<T>> {
    return this.service.patch(url, params || undefined, _object);
  }
  delete<T>(url: string, params?: any, _object = {}): Promise<ResultData<T>> {
    return this.service.delete(url, { params, ..._object });
  }
  download(url: string, params?: object, _object = {}): Promise<BlobPart> {
    return this.service.post(url, params, { ..._object, responseType: "blob" });
  }
}

export default new RequestHttp(config);
