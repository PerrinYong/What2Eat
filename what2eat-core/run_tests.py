#!/usr/bin/env python3
"""
Test runner script for What2Eat project

Provides convenient commands for running different test suites
"""
import sys
import subprocess
import argparse
import os


def run_command(command, description):
    """运行命令并显示结果"""
    print(f"\n🔄 {description}")
    print(f"📝 命令: {' '.join(command)}")
    print("=" * 50)
    
    result = subprocess.run(command, capture_output=False)
    
    if result.returncode == 0:
        print(f"✅ {description} - 成功")
    else:
        print(f"❌ {description} - 失败")
        
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="What2Eat 测试运行器")
    parser.add_argument(
        "--type", 
        choices=["unit", "integration", "all", "smoke", "coverage"],
        default="all",
        help="测试类型"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="详细输出"
    )
    parser.add_argument(
        "--parallel", "-j",
        type=int,
        default=1,
        help="并行测试进程数"
    )
    parser.add_argument(
        "--fail-fast", "-x",
        action="store_true", 
        help="遇到第一个失败就停止"
    )
    
    args = parser.parse_args()
    
    # 切换到项目根目录
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    print("🧪 What2Eat 测试套件")
    print(f"📁 工作目录: {os.getcwd()}")
    
    base_cmd = ["python", "-m", "pytest"]
    
    if args.verbose:
        base_cmd.extend(["-v", "-s"])
    
    if args.fail_fast:
        base_cmd.append("-x")
        
    if args.parallel > 1:
        base_cmd.extend(["-n", str(args.parallel)])
    
    # 根据测试类型构建命令
    if args.type == "unit":
        cmd = base_cmd + ["-m", "unit"]
        return run_command(cmd, "运行单元测试")
        
    elif args.type == "integration": 
        cmd = base_cmd + ["-m", "integration"]
        return run_command(cmd, "运行集成测试")
        
    elif args.type == "smoke":
        cmd = base_cmd + ["-m", "smoke"]
        return run_command(cmd, "运行冒烟测试")
        
    elif args.type == "coverage":
        cmd = base_cmd + [
            "--cov=src",
            "--cov-report=html",
            "--cov-report=term-missing",
            "--cov-fail-under=80"
        ]
        return run_command(cmd, "运行覆盖率测试")
        
    elif args.type == "all":
        # 依次运行所有测试
        results = []
        
        # 1. 单元测试
        cmd = base_cmd + ["-m", "unit"]
        results.append(run_command(cmd, "单元测试"))
        
        # 2. 集成测试
        cmd = base_cmd + ["-m", "integration"]  
        results.append(run_command(cmd, "集成测试"))
        
        # 3. 覆盖率报告
        cmd = base_cmd + [
            "--cov=src",
            "--cov-report=html", 
            "--cov-report=term-missing"
        ]
        results.append(run_command(cmd, "生成覆盖率报告"))
        
        # 总结
        print("\n" + "=" * 60)
        print("🏁 测试总结")
        print("=" * 60)
        
        failed_tests = sum(1 for r in results if r != 0)
        
        if failed_tests == 0:
            print("🎉 所有测试通过！")
            return 0
        else:
            print(f"💥 {failed_tests} 个测试套件失败")
            return 1


if __name__ == "__main__":
    sys.exit(main())