@echo off
chcp 65001 >nul
echo.
echo ========================================
echo   SkillHub Bridge 启动器
echo ========================================
echo.

set PYTHON="C:\Users\liyong\AppData\Local\Programs\Python\Python312\python.exe"

:: 检查 Python 是否存在
if not exist %PYTHON% (
    echo [错误] 找不到 Python，请确认路径正确！
    echo 路径：%PYTHON%
    pause
    exit /b 1
)

:: 检查并安装依赖
echo 正在检查依赖...
%PYTHON% -c "import customtkinter" 2>nul
if errorlevel 1 (
    echo 正在安装依赖包，请稍候...
    %PYTHON% -m pip install customtkinter requests PyYAML Pillow -q
    if errorlevel 1 (
        echo [错误] 依赖安装失败！请手动运行：
        echo %PYTHON% -m pip install customtkinter requests PyYAML Pillow
        pause
        exit /b 1
    )
    echo 依赖安装完成！
) else (
    echo 依赖已就绪
)

echo.
echo 正在启动 SkillHub Bridge...
echo.

%PYTHON% -X utf8 "%~dp0main.py"

if errorlevel 1 (
    echo.
    echo [错误] 程序异常退出，请查看上方错误信息
    pause
)
