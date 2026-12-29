# PNG 分段合成

用 Python 3.10+ 和带 libx264 的 FFmpeg。找不到 FFmpeg 时设置环境变量 FFMPEG 为可执行文件路径。Windows 可用 py -3 替代 python。复制技能目录下的命令到项目中执行时，把脚本名改成对应的完整路径。

双击 assets/starter.html，改字，点「导出 PNG 序列」。支持文件夹写入的桌面 Chrome / Edge 可选一个空文件夹，例如 frames。示例是 4 秒、30 fps、120 张图。

```sh
python scripts/pack.py frames preview.mp4 --fps 30 --count 120 --chunk 60
```

其他项目也可以用。帧图从 000000.png 连续编号，尺寸相同，宽高为偶数。count 是期望帧数；导出时间 t = 帧号 / fps。加音轨用 --audio song.wav。先核对音频长度，脚本不会自动拉伸或修剪。帧率改变需要重新按时间采样，改参数播放旧图会变速。

每块按帧内容、范围和帧率在 frames/.c2v-cache 缓存。重画受影响的 PNG 后换一个输出名再运行，没变化的块会复用。缓存只用可信工程本地生成的文件。脚本检查缺图、尺寸并完整解码计数。片头偏移、动作踩拍、黑场是否合理仍要看片确认。
