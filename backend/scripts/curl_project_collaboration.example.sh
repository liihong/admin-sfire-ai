#!/usr/bin/env bash
# 项目协作 / 排产 API 联调示例（替换 TOKEN、PROJECT_ID、TASK_ID）
BASE="http://127.0.0.1:8000/api/v1/client"
AUTH="Authorization: Bearer YOUR_TOKEN"
PID=1

curl -sS -H "$AUTH" "$BASE/projects/$PID/production-tasks?scope=all&pageNum=1&pageSize=20"
echo ""
curl -sS -H "$AUTH" "$BASE/projects/$PID/production-tasks?scope=mine&pageNum=1&pageSize=20"
echo ""
curl -sS -X PATCH -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"pipeline_status":"editing"}' \
  "$BASE/projects/$PID/production-tasks/TASK_ID"
echo ""