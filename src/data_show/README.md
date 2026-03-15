# data_show 程序说明

## picture.py

1. 程序目的
- 读取 data 目录中的一个数据文件。
- 绘制时域波形与单边 FFT 幅度图。
- 合并保存为一张图片到 buffer 目录。

2. 程序用法
- 修改脚本顶部参数：
  - INPUT_FILE：输入数据文件名。
  - TIME_RANGE_SEC：时域显示范围，设为 None 表示全范围。
  - FFT_RANGE_HZ：频域显示范围，设为 None 表示全范围。
- 安装依赖（如未安装）：
  - pip install matplotlib
- 在项目根目录执行：
  - python src/data_show/picture.py
- 输出：buffer/{输入文件同名}.png。

## speech_show.py

1. 程序目的
- 读取 data 目录中的数字信号。
- 播放音频并显示时域波形。
- 导出 wav 文件到 buffer 目录。

2. 程序用法
- 修改脚本顶部参数：
  - INPUT_FILE：输入数据文件名。
- 安装依赖（按需）：
  - pip install matplotlib sounddevice
  - 若不用 sounddevice，可安装 simpleaudio 作为回退播放库。
- 在项目根目录执行：
  - python src/data_show/speech_show.py
- 输出：buffer/{输入文件同名}.wav。
