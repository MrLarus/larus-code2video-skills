# Larus Code2Video Skills

做《一首乙方的歌》时，我最常跟 AI 说的就是两句话。

“上一版那个动作挺好的，怎么改没了？”<br>
“我说的是刚才那一下，再往前一点……” 😂

后来我让 Codex 做了个审片台。点一句歌词，按 **V**，新旧两版就在同一个时间点来回切。现在我把做动画、改镜头和审片的流程拆成了 3 个 Skills。

**[下载整套，含两条示例视频](https://github.com/MrLarus/larus-code2video-skills/releases/latest/download/larus-code2video-skills.zip)**　·　[只要离线审片台](https://github.com/MrLarus/larus-code2video-skills/releases/latest/download/review.html)

![审片台实测，右侧点字幕，左侧切换版本，底部复制意见](examples/review.png)

## 先玩一下，免安装

用上面的「下载整套」，解压后双击 **review.html**。新版选 `examples/new.mp4`，旧版选 `examples/old.mp4`，字幕选 `examples/keys.srt`。点最后一句，按 V，看看键盘上弹出来的是什么字。

想换成自己的名字？打开 **starter.html**，直接改输入框。两个网页都在本地运行，不上传文件。

## 想让 AI 接着做？

把这句话发给 Codex 👇🏻

```text
帮我安装 https://github.com/MrLarus/larus-code2video-skills 里 skills 目录下的 3 个技能。遇到同名技能先告诉我，不要覆盖。
```

也可以手动把 `skills/` 下的三个文件夹放进 `~/.codex/skills/`，重启 Codex。按你手上的素材挑一个试。

| 现在手里有什么 | 直接这样说 |
| --- | --- |
| 一首歌和歌词 | 用 [$code2video-director](skills/code2video-director/SKILL.md) 先试副歌最难的 15 秒。给我看样片，保留能继续改的工程。 |
| 一版像 PPT 的动画 | 用 [$motion-polish](skills/motion-polish/SKILL.md) 找出最拖的镜头，保留笑点，给我看改前改后的同拍对比。 |
| 两版 MP4 | 用 [$video-review](skills/video-review/SKILL.md) 准备审片台。我想点字幕跳转，把时间码和修改意见一起复制出来。 |

**几个提醒**　审片前按实际帧率填写。中间剪过镜头的两版要分段对齐。做分镜需要校对过的时间码，没时间码先让能听音的 AI 对一遍。改 3D 机位记得保留工程。

脚本用 Python 3.10+，视频处理另需 FFmpeg。用法在各自的 SKILL.md 里。[看分段导出示例](skills/code2video-director/references/export.md)

MIT · [@MrLarus](https://x.com/MrLarus)　感谢 Imaginative Prompting 公开分享代码动画的制作思路。
