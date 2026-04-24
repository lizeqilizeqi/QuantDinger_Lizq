@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"

echo [QuantDinger] 工作目录: %CD%
echo.

REM ---- Docker 是否在 PATH ----
where docker >nul 2>&1
if errorlevel 1 (
  echo 未检测到 docker 命令。请先安装 Docker Desktop: https://docs.docker.com/desktop/setup/install/windows-install/
  pause
  exit /b 1
)

REM ---- 尝试启动 Docker Desktop（若未运行）----
docker info >nul 2>&1
if errorlevel 1 (
  if exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" (
    echo Docker 引擎未就绪，正在尝试启动 Docker Desktop...
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    echo 等待 Docker 引擎启动（最多约 3 分钟）...
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
      "$d=(Get-Date).AddMinutes(3); do { docker info 2>$null ^| Out-Null; if ($LASTEXITCODE -eq 0) { exit 0 }; Start-Sleep -Seconds 3 } while ((Get-Date) -lt $d); exit 1"
    if errorlevel 1 (
      echo Docker 引擎仍未就绪。请手动打开 Docker Desktop，待托盘图标就绪后再运行本脚本。
      pause
      exit /b 1
    )
  ) else (
    echo Docker 引擎未运行，且未找到 Docker Desktop 默认安装路径。
    echo 请先安装并启动 Docker Desktop。
    pause
    exit /b 1
  )
)

REM ---- 后端环境文件 ----
if not exist "backend_api_python\.env" (
  echo 首次运行: 从 env.example 创建 backend_api_python\.env
  copy /Y "backend_api_python\env.example" "backend_api_python\.env" >nul
)

REM ---- SECRET_KEY 不能为示例默认值，否则后端容器会拒绝启动 ----
findstr /R /C:"^SECRET_KEY=quantdinger-secret-key-change-me$" "backend_api_python\.env" >nul 2>&1
if not errorlevel 1 (
  echo 正在生成随机 SECRET_KEY...
  set "QD_NEWKEY="
  for /f "delims=" %%K in ('py -c "import secrets; print(secrets.token_hex(32))" 2^>nul') do set "QD_NEWKEY=%%K"
  if not defined QD_NEWKEY for /f "delims=" %%K in ('python -c "import secrets; print(secrets.token_hex(32))" 2^>nul') do set "QD_NEWKEY=%%K"
  if not defined QD_NEWKEY (
    echo 错误: 需要 Python ^(py 或 python^) 以生成 SECRET_KEY，或请手动编辑 backend_api_python\.env 中的 SECRET_KEY。
    pause
    exit /b 1
  )
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "(Get-Content 'backend_api_python\.env') -replace '^SECRET_KEY=.*$', 'SECRET_KEY=!QD_NEWKEY!' | Set-Content 'backend_api_python\.env' -Encoding UTF8"
)

REM ---- 拉起 Compose（优先 docker compose v2）----
REM 先尝试构建+启动；若因网络拉不到基础镜像而失败，则仅用本地已有镜像启动（仍可正常使用旧镜像）
echo.
echo [Docker] 第 1 步: docker compose up -d --build  （需能访问镜像仓库以拉取/校验基础镜像）
set "QD_COMPOSE_OK=0"
docker compose version >nul 2>&1
if not errorlevel 1 (
  docker compose up -d --build
) else (
  docker-compose up -d --build
)
if not errorlevel 1 (
  set "QD_COMPOSE_OK=1"
)

if "!QD_COMPOSE_OK!"=="0" (
  echo.
  echo ------------------------------------------------------------------
  echo 第 1 步失败: 出现 load metadata / failed to resolve 等属常见情况，
  echo 多因本机连不上 Docker Hub 或拉取超时而无法校验基础镜像。与项目 Python 代码无直接关系。
  echo.
  echo 第 2 步: 尝试不重新构建、仅用本机已下载的镜像启动（你仍可能看到上一步已打印的红色错误，可忽略）...
  echo ------------------------------------------------------------------
  docker compose version >nul 2>&1
  if not errorlevel 1 (
    docker compose up -d
  ) else (
    docker-compose up -d
  )
  if errorlevel 1 (
    echo.
    echo 仍无法启动。请检查:
    echo   1^) 代理或公司网络是否拦截 Docker Hub 与 auth.docker.io
    echo   2^) 在项目根目录复制 .env.example 为 .env，并设置可用的 IMAGE_PREFIX（见 .env.example 内说明）
    echo   3^) 若从未成功构建过，需在网络正常时至少成功执行一次构建以下载镜像
    pause
    exit /b 1
  )
  echo.
  echo 提示: 第 2 步已成功。本次未重新构建，使用的是本机已有镜像，网站一般仍可打开。
  echo   - 仅改 backend 源码时: 项目已挂载 ./backend_api_python 到容器，可执行: docker compose restart backend
  echo   - 需重新做镜像/基础镜像有更新时: 先解决网络或配置 IMAGE_PREFIX 后再: docker compose build ^&^& docker compose up -d
  echo.
)

echo.
echo 已启动。正在打开默认浏览器...
echo 地址: http://localhost:8888
echo 默认账号: quantdinger  密码: 123456
echo 健康检查: http://localhost:5000/api/health
echo.
REM 稍等片刻再打开，避免前端容器刚就绪时尚未监听
timeout /t 2 /nobreak >nul
start "" "http://localhost:8888"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Set-Clipboard -Value 'quantdinger'"
echo 已将默认用户名 quantdinger 复制到剪贴板，登录框可粘贴。
echo 若页面暂时无法访问，请稍等几秒后刷新。
echo.
pause
endlocal
exit /b 0
