@echo off
echo 正在自动上传项目到GitHub...
echo.

echo 步骤1：打开GitHub创建仓库页面
start https://github.com/new

echo.
echo 请在打开的网页中填写：
echo - Repository name: bite_claude_dingding_jiankong
echo - Description: Claude API连通性测试工具，支持批量测试、钉钉通知和详细报告生成
echo - 选择 Public
echo - 点击 Create repository
echo.

pause

echo 步骤2：执行Git推送命令
cd /d "E:\claude_code\hongmeng\youxi"

echo 当前目录：%cd%
echo.

echo 正在推送到GitHub...
git remote -v
git push -u origin main

if %errorlevel% neq 0 (
    echo.
    echo 推送失败，可能需要认证。请尝试以下方法之一：
    echo.
    echo 方法1：使用Personal Access Token
    echo 1. 访问 https://github.com/settings/tokens
    echo 2. Generate new token - repo权限
    echo 3. 复制token
    echo 4. 运行：git remote set-url origin https://dayu1024:YOUR_TOKEN@github.com/dayu1024/bite_claude_dingding_jiankong.git
    echo 5. 再次运行：git push -u origin main
    echo.
    echo 方法2：使用GitHub Desktop
    echo 1. 下载并安装 GitHub Desktop
    echo 2. 登录你的GitHub账户
    echo 3. Add existing repository - 选择此文件夹
    echo 4. Publish to GitHub
) else (
    echo.
    echo ✅ 项目上传成功！
    echo 项目地址：https://github.com/dayu1024/bite_claude_dingding_jiankong
    start https://github.com/dayu1024/bite_claude_dingding_jiankong
)

echo.
pause