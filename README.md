# Code2Video Skills

“只换个字，弹起来的时间别动。”

做动画时，这种小改动最容易把我绕进去。新版的镜头顺了，上一版好笑的地方却没了。后来我就把要保留的细节写在分镜里，改完按 **V**，在同一个位置来回看。

这套包里有 **3 个技能、4 个离线网页和两条示例视频**。只想看片的话，下载网页就能用，不必装技能。

**[下载整套](https://github.com/MrLarus/larus-code2video-skills/releases/latest/download/larus-code2video-skills.zip)**　·　[只下载审片台](https://github.com/MrLarus/larus-code2video-skills/releases/latest/download/review.html)

![点字幕和动作标记，在同一时刻切版、记录多条修改意见](examples/review.png)

## 拿两条小片试试

解压后打开 **review.html**，新版选 `examples/new.mp4`，旧版选 `examples/old.mp4`，分镜选 `examples/shots.json`。点最后一句，再按 **V**。看到「改」变成「行」了吗？

点「记一条」可以把几处意见攒在一起。下次打开视频，载入导出的 `edits.json`，点哪条就回到哪一处。关网页前记得导出，文件只在本机处理。

| 想试什么 | 打开哪个文件 |
| --- | --- |
| 把弹出的字换成自己的名字 | **starter.html**　改输入框，拖进度条看回弹 |
| 听着声音做分镜 | **board.html**　导入录音和字幕，按 M 标重音，导出 shots.json |
| 到底是快了还是慢了 | **impact.html**　选 new.mp4 和 shots.json，点「检查落点」，看键帽压到底的前后帧 |

## 交给 AI 接着做

把解压后的文件夹交给你的编程助手，发这句就行。

```text
从这个文件夹的 skills 目录安装三个技能。先看各自的 SKILL.md，已有同名技能先提醒我。装好后用示例讲讲，怎么只改弹出来的字，不动回弹时间？
```

- **[代码视频导演](skills/code2video-director/SKILL.md)**　用 `$code2video-director` 先试最难的一镜，留好能继续改的工程。
- **[运镜和卡点](skills/motion-polish/SKILL.md)**　用 `$motion-polish` 找出慢半拍的地方，改完给我看同一时刻的前后对比。
- **[本地审片](skills/video-review/SKILL.md)**　用 `$video-review` 核对两版，把待改意见带回分镜。

网页可独立用。进阶脚本的本地运行要求和参数见 [分段导出](skills/code2video-director/references/export.md)。[MIT 许可](LICENSE)
