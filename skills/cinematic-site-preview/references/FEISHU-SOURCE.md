# 飞书文档原文摘录（相关章节）

👀 两分钟看到效果（不需要会编程）
1. 打开 GitHub 仓库，点绿色的 Code 按钮，选 Download ZIP
2. 解压
3. 打开 assets/template 文件夹，双击 index.html
现在看到的是深海示例，用滚轮或方向键翻页。
想看大漠、森林示例，需要开本地小服务器（浏览器不允许直接从硬盘读取图片和视频）。先安装 Python（Windows 安装时勾选 Add Python to PATH），在 assets/template 文件夹里面打开终端，运行：
python -m http.server 8000
macOS / Linux 把 python 换成 python3。终端不要关，浏览器打开：
暂时无法在飞书文档外展示此内容
看完在终端按 Ctrl + C 关闭服务器。
小技巧：Windows 下打开 assets/template 文件夹，在地址栏输入 cmd 回车，终端就直接开在正确的位置。

❓ 常见问题
不会写代码能用吗？
 能。用 AI 助手只要描述需求；自己改也只需要改 theme.js 里的文字。
免费吗？能接单吗？
 免费，MIT 许可。你自己放进去的图片、视频和文字，要确保有权使用。
大漠或森林页面是黑的、没有图？
 你是直接双击打开的。按「两分钟看到效果」启动本地服务器。
提示找不到 python？
 Windows 试试 py -m http.server 8000，macOS 用 python3；或重装 Python 并勾选 Add to PATH。
改了没变化？
 强制刷新：Windows 按 Ctrl + F5，macOS 按 Cmd + Shift + R。
手机能看吗？
 能，支持触屏滑动。竖屏会裁掉场景两侧，请自己检查。开启「减少动态效果」的访问者会看到普通滚动页面。Safari 和真机测试还很少，遇到问题请到仓库提 issue：https://github.com/lichuanjie31-prog/cinematic-scroll-story/issues
能做其他语言吗？
 能，改主题里的 lang。中文有专门的标题间距（参考茶山示例）。
