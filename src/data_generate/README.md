# data_generate 程序说明

## cos.py

1. 程序目的
- 生成余弦基带信号。
- 将信号映射为 uint16 并保存到 data 目录。
- 自动分配未占用序号。

2. 程序用法
- 修改脚本顶部参数：
  - FREQUENCY_HZ：余弦频率。
  - SAMPLE_RATE_HZ：采样率。
  - SAMPLE_COUNT：采样点数。
- 在项目根目录执行：
  - python src/data_generate/cos.py
- 输出：data/B_fs{SAMPLE_RATE_HZ}_n{SAMPLE_COUNT}_{serial}.txt。

## speech_receive.py

1. 程序目的
- 录制语音并转换为 baseband 数据。
- 保存为项目规范的 uint16 文本文件。
- 自动分配未占用序号。

2. 程序用法
- 修改脚本顶部参数：
  - RECORD_SECONDS：录音时长（秒）。
  - SAMPLE_RATE_HZ：采样率。
  - SPEECH_CONTENT：语音内容描述（写入数据描述行）。
- 安装依赖（如未安装）：
  - pip install sounddevice matplotlib
- 在项目根目录执行：
  - python src/data_generate/speech_receive.py
- 输出：data/B_fs{SAMPLE_RATE_HZ}_n{实际点数}_{serial}.txt。
