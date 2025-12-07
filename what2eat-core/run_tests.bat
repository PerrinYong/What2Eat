@echo off
REM What2Eat 单元测试运行脚本
REM 
REM 使用说明:
REM   run_tests.bat          - 运行所有测试
REM   run_tests.bat unit     - 只运行单元测试
REM   run_tests.bat coverage - 生成覆盖率报告

echo.
echo ========================================
echo    What2Eat 单元测试运行器
echo ========================================
echo.

cd /d "%~dp0"

REM 设置虚拟环境Python路径
set PYTHON_EXE=..\..\..venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" (
    echo ❌ 错误: 未找到虚拟环境Python
    echo 路径: %PYTHON_EXE%
    echo 请先创建虚拟环境或使用系统Python
    set PYTHON_EXE=python
)

REM 检查Python环境
echo 🔍 检查Python环境...
"%PYTHON_EXE%" --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 错误: 无法运行Python
    pause
    exit /b 1
)

REM 检查pytest是否安装
echo 🔍 检查pytest是否安装...
"%PYTHON_EXE%" -c "import pytest" >nul 2>&1
if %errorlevel% neq 0 (
    echo 📦 安装测试依赖...
    "%PYTHON_EXE%" -m pip install pytest pytest-mock pytest-cov coverage pyyaml
    if %errorlevel% neq 0 (
        echo ❌ 依赖安装失败
        pause
        exit /b 1
    )
)

REM 根据参数选择测试类型
set TEST_TYPE=%1
if "%TEST_TYPE%"=="" set TEST_TYPE=all

echo 🧪 运行测试类型: %TEST_TYPE%
echo.

if "%TEST_TYPE%"=="unit" goto run_unit
if "%TEST_TYPE%"=="integration" goto run_integration
if "%TEST_TYPE%"=="coverage" goto run_coverage
if "%TEST_TYPE%"=="all" goto run_all

:run_unit
echo 🔬 运行单元测试...
"%PYTHON_EXE%" -m pytest tests/ -m unit -v --tb=short
goto end

:run_integration
echo 🔧 运行集成测试...
"%PYTHON_EXE%" -m pytest tests/ -m integration -v --tb=short
goto end

:run_coverage
echo 📊 生成覆盖率报告...
"%PYTHON_EXE%" -m pytest tests/ --cov=src --cov-report=html --cov-report=term-missing
echo.
echo 📁 覆盖率报告已生成到: htmlcov/index.html
goto end

:run_all
echo 🔬 运行单元测试...
"%PYTHON_EXE%" -m pytest tests/ -m unit -v --tb=short
if %errorlevel% neq 0 goto test_failed

echo.
echo 🔧 运行集成测试...
"%PYTHON_EXE%" -m pytest tests/ -m integration -v --tb=short
if %errorlevel% neq 0 goto test_failed

echo.
echo 📊 生成覆盖率报告...
"%PYTHON_EXE%" -m pytest tests/ --cov=src --cov-report=html --cov-report=term-missing

echo.
echo ✅ 所有测试完成！
echo 📁 覆盖率报告: htmlcov/index.html
goto end

:test_failed
echo.
echo ❌ 测试失败！
pause
exit /b 1

:end
echo.
echo 🏁 测试运行完成
pause