# XECKernel Ultra APK – 32/128 线程下载 + 安装

## 来源（GitHub Release 官方源）
- Repo: https://github.com/byBOOK10086/XECKernelPro
- Release: v31472-cf8ff4ed
- Asset: `XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk`
- Size: 25,277,964 bytes
- SHA256: `aff5c6b80edcc680c01f42d3ff0c48f4e29991e51497551784be412bc4a955ba`

## 脚本
- `xeck_dl.py` — 支持重定向的 HTTP Range 多线程下载器
  - `python3 xeck_dl.py <输出路径> <线程数>`  （默认 32 线程）
  - 每个线程使用独立 Range 请求，通过 `os.pwrite` 直接写入各自偏移
  - 支持 GitHub Release 302 重定向到 objects.githubusercontent.com

## 本机安装记录
- 下载耗时 11.2 s（32 线程，平均 2.16 MB/s）
- ZIP CRC 校验：通过（316 个条目）
- 因 /sdcard FUSE 上下文限制，pm install 需先将 APK 复制到 `/data/local/tmp/`
- 安装结果：Success
- 包名：`com.xecpro.kernel`
- 版本：`v31472-cf8ff4ed` (versionCode 31472)
- minSdk 31 / targetSdk 37

## 备注
- 原始镜像源 http://42.193.123.248:5248/ 连接被重置，5244 端口可访问但速度极慢（~0.1 MB/s）
- GitHub Release 源速度更快且校验一致
