@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

echo [QuantDinger] 停止并移除本项目的 Compose 容器（数据卷保留）...
echo 工作目录: %CD%
echo.

docker compose version >nul 2>&1
if not errorlevel 1 (
  docker compose down
) else (
  docker-compose down
)

if errorlevel 1 (
  echo 执行失败。请确认 Docker 已运行，且当前目录为 QuantDinger 项目根目录。
  pause
  exit /b 1
)

echo.
echo 已关闭 QuantDinger 相关容器。
echo 如需同时删除数据卷，请手动执行: docker compose down -v
echo.
pause
endlocal
exit /b 0
