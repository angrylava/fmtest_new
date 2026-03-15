# buffer 目录说明

本目录用于存放原始输入文件、处理中间结果，以及部分辅助处理脚本。

## 文件类型

- 原始输入
  - data2.txt：待转换的原始数据文件。
- 中间结果
  - *.png：波形或频谱图。
  - *.wav：导出的音频文件。
- 处理脚本
  - data2_to_baseband.py
  - data_upsample.py
  - fir_bandpass.py

## 程序说明

### data2_to_baseband.py

1. 程序目的
- 读取 buffer/data2.txt 中的原始数据。
- 将其转换为 data 目录可直接使用的 baseband 规范文件。
- 自动分配不冲突的序号，输出为 B_fs..._n..._serial.txt。

2. 程序用法
- 先按需修改脚本顶部内置参数：
  - INPUT_RAW_FILE：输入文件名，默认 data2.txt。
  - DEFAULT_SAMPLE_RATE_HZ：输出采样率，默认 48000。
  - INPUT_SIGN_MODE：0 表示输入按无符号解析，1 表示输入按有符号解析。
- 在项目根目录执行：
  - python buffer/data2_to_baseband.py
- 输出位置：data/。

### data_upsample.py

1. 程序目的
- 对已有 baseband 文件进行重采样（线性插值）。
- 将采样率提升或变更到目标采样率，输出新的 baseband 文件。
- 保留输入文件序号，便于链路追踪。

2. 程序用法
- 先按需修改脚本顶部内置参数：
  - INPUT_BASEBAND_FILE：data 目录中的输入文件名。
  - TARGET_SAMPLE_RATE_HZ：目标采样率。
- 在项目根目录执行：
  - python buffer/data_upsample.py
- 输出位置：data/，输出名格式为 B_fs{目标采样率}_n{新点数}_{原序号}.txt。

### fir_bandpass.py

1. 程序目的
- 对输入信号进行 FIR 带通滤波。
- 自动搜索并选择指定 tap 范围内表现更好的奇数 tap 数。
- 输出带通后的数据文件，文件名前缀为 fir_。

2. 程序用法
- 先按需修改脚本顶部内置参数：
  - INPUT_SIGNAL_NAME：data 目录中的输入文件名。
  - SAMPLE_RATE_HZ：用于滤波器设计与输出头信息的采样率。
  - PASSBAND_START_HZ：通带起始边界二元组 (low, high)。
  - STOPBAND_START_HZ：阻带起始边界二元组 (low, high)。
  - MIN_TAPS、MAX_TAPS：自动搜索 tap 的范围（内部仅使用奇数 tap）。
- 在项目根目录执行：
  - python buffer/fir_bandpass.py
- 输出位置：data/，输出名格式为 fir_{输入文件名}。
