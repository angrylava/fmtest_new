# data 目录说明

本目录用于存放符合项目规范的数据文件。

## 文件命名规范

命名格式：

B/M/D_fs(num)_n(num)_(serial).txt

字段含义：

- B：baseband（基带信号）
- M：modulated（调制信号）
- D：demodulated（解调信号）
- fs(num)：采样率
- n(num)：采样点数
- (serial)：序号，用于区分同类数据

示例：

- B_fs48000_n48000_6.txt
- M_fs48000_n48000_6.txt
- D_fs48000_n48000_6.txt

## 文件内容规范

每个数据文件至少 3 行，结构固定如下。

1. 第 1 行：元信息

格式：

# fs = (num) , n =  (num) , type = uint16

说明：

- 当前统一使用 uint16。
- 数据区每行一个四位十六进制数。

2. 第 2 行：信号描述

格式：

# baseband/modulated/demodulated , 说明字段

建议字段：

- baseband
  - 来源信息（例如 cos 或 speech）
  - cos 建议包含 f=频率
  - speech 建议包含 content=语音内容摘要
- modulated
  - fc=载波频率
  - kf=频偏系数
  - name=输入基带文件名
- demodulated
  - fd=下变频频率
  - cutoff=低通截止频率

3. 第 3 行及以后：数据区

- 每行仅一个 16 进制数据。
- 行首不加空格。
