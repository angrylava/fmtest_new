# mo_de 程序说明

## modulate.py

1. 程序目的
- 读取基带文件并执行 FM 正交调制。
- 展示调制后波形。
- 保存调制结果到 data 目录，序号继承输入文件。

2. 程序用法
- 修改脚本顶部参数：
  - INPUT_BASEBAND_FILE：输入基带文件名。
  - CARRIER_FREQ_HZ：载波频率。
  - KF：频偏系数。
- 安装依赖（如未安装）：
  - pip install matplotlib
- 在项目根目录执行：
  - python src/mo_de/modulate.py
- 输出：data/M_fs{输入fs}_n{点数}_{输入序号}.txt。

## demodulate.py

1. 程序目的
- 读取调制信号并执行 FM 正交解调。
- 展示解调后波形。
- 保存解调结果到 data 目录，序号继承输入文件。

2. 程序用法
- 修改脚本顶部参数：
  - INPUT_MODULATED_FILE：输入调制文件名。
  - DOWNCONVERT_FREQ_HZ：下变频频率。
  - LOWPASS_CUTOFF_HZ：低通截止频率。
  - DEMOD_KF：解调使用的频偏系数。
- 安装依赖（如未安装）：
  - pip install matplotlib
- 在项目根目录执行：
  - python src/mo_de/demodulate.py
- 输出：data/D_fs{输入fs}_n{点数}_{输入序号}.txt。
