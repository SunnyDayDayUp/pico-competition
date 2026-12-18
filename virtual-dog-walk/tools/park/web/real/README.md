# 动作对照的实拍帧

两段均为 [Pexels 授权](https://www.pexels.com/license/)的实拍素材。下列帧编号从 0 起。裁切取景后按从左到右、从上到下每行 8 帧排列为 WebP，供网页离线逐帧同步播放。只取视频图像，无音轨。页面保留作者和原片链接。

- [Brixiv · Side View of Dog Running in Slow Motion](https://www.pexels.com/video/side-view-of-dog-running-in-slow-motion-9898378/) · 1280 × 720，24000/1001 fps，第 30–133 帧，取左上角 (624, 200) 的 448 × 252 区域。原片已慢放。
- [Yaroslav Shuraev · A Dog Jumping on the Bench](https://www.pexels.com/video/a-dog-jumping-on-the-bench-8499342/) · 1280 × 720，24 fps，第 12–83 帧，取 (0, 72) 的 864 × 648 区域，缩放至 512 × 384。起跳时脚在画外，前脚部分时间被身体遮挡。

用 tools/park/record-review.mjs 将原片的收腿、蹬伸、接地、收后脚和转身等阶段映射到模拟步。对照页 1× 沿用原片播放时间，黑柴按关键动作分段调整时间。脚掌指示仅测量模型，两犬的体型、速度与场地不同。公园中动作仍按模拟时间执行。
