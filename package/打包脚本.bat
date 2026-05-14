@echo off
chcp 65001 >nul
echo ========================================
echo   兼职答疑AI评估系统 - 打包工具 v1.0
echo ========================================
echo.

set PROJECT_DIR=%~dp0
set PROJECT_NAME=兼职答疑AI评估系统
set VERSION=v1.0
set DATE=%date:~0,4%%date:~5,2%%date:~8,2%
set OUTPUT_NAME=%PROJECT_NAME%_%VERSION%_%DATE%.zip

echo 正在创建压缩包...
echo 项目目录: %PROJECT_DIR%
echo 输出文件: %OUTPUT_NAME%
echo.

cd /d "%PROJECT_DIR%"

REM 创建临时打包目录
if exist temp_package rmdir /s /q temp_package
mkdir temp_package

REM 复制所有必需文件
echo [1/4] 复制核心文件...
copy main.py temp_package\ >nul
copy config.yaml temp_package\ >nul
copy README.md temp_package\ >nul
copy 01_系统架构.md temp_package\ >nul

echo [2/4] 复制模块文件...
if not exist temp_package\modules mkdir temp_package\modules
copy modules\*.py temp_package\modules\ >nul

echo [3/4] 复制脚本和模板...
if not exist temp_package\scripts mkdir temp_package\scripts
copy scripts\*.py temp_package\scripts\ >nul
if not exist temp_package\templates mkdir temp_package\templates
copy templates\*.html temp_package\templates\ >nul

echo [4/4] 复制文档...
if not exist temp_package\docs mkdir temp_package\docs
copy docs\*.md temp_package\docs\ >nul

REM 复制示例数据（如果有）
if exist data\*.xlsx (
    if not exist temp_package\data mkdir temp_package\data
    copy data\*.xlsx temp_package\data\ >nul
)
if exist data\*.csv (
    if not exist temp_package\data mkdir temp_package\data
    copy data\*.csv temp_package\data\ >nul
)

REM 复制评估结果
if exist output\effective_answers.json (
    if not exist temp_package\output mkdir temp_package\output
    copy output\effective_answers.json temp_package\output\ >nul
)
if exist output\evaluation_results.json (
    if not exist temp_package\output mkdir temp_package\output
    copy output\evaluation_results.json temp_package\output\ >nul
)

REM 复制打包清单
copy package\打包清单.json temp_package\ >nul

REM 创建zip
echo.
echo 正在压缩...
powershell -command "Compress-Archive -Path 'temp_package\*' -DestinationPath '%OUTPUT_NAME%' -Force"

REM 清理临时目录
rmdir /s /q temp_package

REM 移动到output目录
if not exist output mkdir output
move /y "%OUTPUT_NAME%" "output\%OUTPUT_NAME%" >nul

echo.
echo ========================================
echo   打包完成!
echo ========================================
echo.
echo 输出文件: output\%OUTPUT_NAME%
echo.
echo 使用方法:
echo   1. 解压到目标目录
echo   2. 安装依赖: pip install pandas openpyxl pyyaml
echo   3. 运行: python main.py --chat data/聊天记录.xlsx --roster data/成员名单.xlsx
echo.
pause
