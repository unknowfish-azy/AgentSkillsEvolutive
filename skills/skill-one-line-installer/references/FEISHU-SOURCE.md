# 飞书文档原文摘录（相关章节）

⚡ 最省事：让 AI 自己装
把下面这句话发给 Codex、Claude Code、DeepSeek 或你在用的其他模型：
根据 https://github.com/lichuanjie31-prog/cinematic-scroll-story/tree/main 安装这个 skill
前提是这个助手能在你电脑上运行命令、写文件（Claude Code、Codex、Cursor 这类工具，里面接 DeepSeek 或其他模型都可以）。纯网页聊天窗口装不了，请看下面「只能聊天的模型」。
🛠 手动安装
方式一：npx（已装 Node.js）
npx skills add https://github.com/lichuanjie31-prog/cinematic-scroll-story
按提示选择要装给哪些助手，装完新开一个会话。
方式二：Claude Code
macOS / Linux：
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git ~/.claude/skills/cinematic-scroll-story
Windows（PowerShell）：
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git "$env:USERPROFILE\.claude\skills\cinematic-scroll-story"
没装 git？下载 ZIP，解压到 skills 文件夹里，并把文件夹改名为 cinematic-scroll-story。
方式三：Codex
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git ~/.codex/skills/cinematic-scroll-story
Windows 把目标路径换成 "$env:USERPROFILE\.codex\skills\cinematic-scroll-story"。
方式四：Cursor 或其他能读文件的 agent
把整个文件夹放进项目，提需求时先说：
先读 cinematic-scroll-story/SKILL.md，再帮我做一个关于……的网站。
方式五：只能聊天、不能读文件的模型
打开仓库里的 PROMPT.md，填上你的主题，连同它指定的示例文件一起发给模型。模型会返回一份 theme.js，用它覆盖 assets/template/theme.js，刷新页面即可。
