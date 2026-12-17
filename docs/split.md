# 云朵分屏的左右清单、竖线按钮与退出排查

适用样车为宝骏云朵 460 Max 灵犀版（EQ100），车机版本 **802-3**，系统为 LingOS 4.8.2、Android 9。[本车配置](../README.md#实测车辆与适用范围) · [打包、签名和管理员 ADB 推送](split-deploy.md)

**能在分屏里选到应用，不代表系统会一直允许它分屏。** 先判断故障出在哪一步。

| 现象 | 先检查哪里 |
| --- | --- |
| 列表没图标，或者从某个位置起整段消失 | 左右 JSON、解析错误、应用在当前用户下是否已安装 |
| 有图标但点了打不开 | 包名和启动 Activity 是否对应、入口能否由外部启动 |
| 竖线按钮挡住内容，隐藏后仍点不动 | 分隔条的布局与独立窗口触摸标志 |
| 能打开，用一阵子突然返回桌面 | 多窗口管理服务的运行中复查、两侧顶层包名、是否收到 Home 事件 |
| 同签名更新仍提示 persistent app | [检查清单身份和实际安装路径](split-deploy.md#签名与共享身份) |

## 左右清单

本车选择器的包名为 `com.sgmw.lingos.splitscreen`。用 `adb shell pm path com.sgmw.lingos.splitscreen` 查看当前生效 APK。本次得到 `/system/priv-app/SGMWSplitScreen/SGMWSplitScreen.apk`。下表中前两个路径都在这个 APK **内部**，单独把一个 JSON 放到车机存储目录不会替换它。

| 用途 | 文件或资源 | 本车变化 |
| --- | --- | --- |
| 左栏，host，索引 0 | `assets/host_screen_apps.json` | 5 → 4，仅移除改版高德 |
| 右栏，guest，索引 1 | `assets/guest_screen_apps.json` | 7 → 7，原文件逐字节保留 |
| 运行中的复查 | 另一个 APK 的 `array/multi_screen_app` | 5 个包名，未修改 |

### 修改前实车画面

![改动前两边均可选高德，竖线中间有上下排列的两个圆形按钮](images/split-picker-before.png)

这是车主此前使用的改版，已经与最早的原厂清单不同。拍摄时**尚未**移除左侧高德和竖线按钮。车主重启后确认去按钮效果，当前没有配套的修改后实车截图。

### 修改后的清单与管理服务对照

数字表示该侧列表中的位置。最后一列是本车管理服务静态资源的比对结果，不代表所有使用场景都经过验证。

| 应用 | packageName | 左栏 | 右栏 | 管理服务名单 |
| --- | --- | ---: | ---: | --- |
| 智能行车 | `com.dji.autoivi` | 1 | — | 有 |
| 原厂导航 | `com.desaysv.psmap` | 2 | 5 | 有 |
| 原厂音乐 | `com.sgmw.lingos.sgmwmediamusic` | 3 | 6 | 有 |
| 电台 | `com.sgmw.lingos.sgmwradio` | 4 | 7 | 有 |
| 改版高德 | `com.autonavi.amapauto` | — | 1 | 无，本次复查未通过 |
| 哔哩哔哩 | `com.bilibili.bilithings` | — | 2 | 无 |
| QQ 音乐 | `com.tencent.qqmusiccar` | — | 3 | 无 |
| 爱奇艺 | `com.arcvideo.car.iqy.video` | — | 4 | 无 |
| 分屏选择器 | `com.sgmw.lingos.splitscreen` | — | — | 有 |

### 怎样增删

1. 从个人备份的工作副本提取两份 JSON，保留 `assets/` 结构，原件另存。将 APK 当作 ZIP 查看即可。以下示例假定工作副本放在仓库之外。
2. 在目标车机确认应用包名和启动入口。可用下面的只读查询查找桌面入口，把末尾示例包名换成目标包名。若输出是 `包名/.MainActivity`，JSON 中的类名写为 `包名.MainActivity`。若返回多个候选、无入口或只有内部页面，先核实目标版本，不要凭显示名称猜类名。
3. 只改需要的那一侧。新增时把一个完整对象插入数组，删除时按 `packageName` 精确匹配整项。保留其他条目、次序和额外字段。两侧分别去重，同一应用可以同时存在于两侧。
4. 保存为 UTF-8 的合法 JSON 数组。对象之间用逗号分隔，末项后不加逗号。改完对比源文件，再进行[打包与校验](split-deploy.md)。

```sh
adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER org.example.demo
```

下例是**右侧高德的一条记录**。本车的入口类名比较特殊，其他版本应重新核对。不要用这一项覆盖整个数组，也不要给已包含高德的右栏重复添加。

```json
{
  "name": "高德地图",
  "packageName": "com.autonavi.amapauto",
  "launchActivity": "com.autonavi.auto.remote.fill.UsbFillActivity"
}
```

本版 `AppUtil.getApps` 读取包名与启动类，`retrieveAppInfo` 再向系统取图标和应用名。只改 `name` 不一定改变显示名称。未安装的包可能被跳过，缺少必要字段则可能中断后续解析。只有图标还不能证明 Activity 能启动。左侧页面对智能行车还有单独的补充逻辑。

### 可选的离线编辑工具

[split_lists.py](../tools/split_lists.py) 需要 Python 3.9 或更新版本。只读输入目录，输出到**不存在的新目录**，只写所选的一份 JSON。不会改 APK、上传文件或连接车机。以下命令在仓库根目录运行，`../offline/assets` 是个人工作副本。最后一条为虚构的新增示例。

```sh
python tools/split_lists.py ../offline/assets left check
python tools/split_lists.py ../offline/assets right check
python tools/split_lists.py ../offline/assets left remove com.autonavi.amapauto --out ../left-edited
python tools/split_lists.py ../offline/assets right add org.example.demo 示例应用 org.example.demo.MainActivity --out ../right-example
```

第三条复现这台车的左栏改动。右侧原件直接保留。工具不负责验证目标程序是否安装、能否多窗口运行或已被管理服务接受。

## 竖线中间的两个推送按钮

这两个按钮属于分屏选择器的 `ui.dialog.DividerDialog`，与高德地图布局无关。它们负责请求退出一侧的分屏，和工具栏上的左右互换功能应分开看待。

| 元素 | 本车资源标识 | 对应关系 |
| --- | --- | --- |
| 中间细线 | `img_divider_line` | 使用 `control_line`，保留居中位置 |
| 上方按钮 | `img_close_icon_right` | 图形 `ic_push_to_right`，处理时取当前 host 包名 |
| 下方按钮 | `img_close_icon_left` | 图形 `ic_push_to_left`，处理时取当前 guest 包名 |

**第一处改布局。** 解码后的资源名为 `res/layout/dialog_divider.xml`，本次编译包内对应 `res/ci.xml`。其他构建要按资源表和控件 ID 定位。保留外层容器、细线和两个 ImageView 的 ID、尺寸与相对位置，只在包住两个按钮的内层 `RelativeLayout` 上设置以下属性。

```xml
android:visibility="invisible"
android:importantForAccessibility="noHideDescendants"
```

`invisible` 保留测量尺寸，避免外层按内容测量时宽度变小、细线中心偏移。直接删除控件还可能令原有查找和事件绑定拿到空值。不要把整条竖线的父容器一起隐藏。[Android View 可见性与无障碍说明](https://developer.android.com/reference/android/view/View#INVISIBLE)

**第二处改触摸。** 按钮不可见时，承载它们的窗口仍可能接收触摸。本车只在 `DividerDialog` 创建的分隔条窗口上增加一位标志，保留原有类型、位置和尺寸。源码等价写法如下，`params` 代表该窗口的布局参数。

```java
params.flags |= WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE;
```

本次标志由 `0x01020328` 变成 `0x01020338`，仅相差 `0x10`。原始值和二进制偏移不通用。这个标志作用于整个分隔窗口，按钮和其他依赖此窗口的触摸动作都会失效。下层窗口能否接收事件还取决于系统分发规则。[Android 窗口标志说明](https://developer.android.com/reference/android/view/WindowManager.LayoutParams#FLAG_NOT_TOUCHABLE)

**验收与恢复。** 停车确认有其他退出途径，再检查细线位置、原按钮区域的触摸、原车返回操作和两侧应用。原有行车状态判断没有改动。恢复时必须同时恢复布局与窗口标志，单独显示图标可能导致按钮可见却点不动。

## 一次主动退出

**现象**　智能行车拉起分屏，右侧选择高德。使用一段时间后突然回桌面，重新进入却很快。去按钮之前也出现过类似症状。下面只解释抓到证据的这一次。

**负责复查的组件**　`SGMWMultiManagerService`，包名 `com.example.multimanagerservice`，样本版本 `18.01.01`，位于 `/system/priv-app/SGMWMultiManagerService/SGMWMultiManagerService.apk`。其中 `MultiManagerService` 从自身的 `R.array.multi_screen_app` 读取包名数组，按完整字符串比对。解码后可在 `res/values/` 中搜索 `multi_screen_app`，不要假定一定在某个固定 XML 文件中。

以下是按相对时间整理的事件摘要，不含原始日志、精确日期、设备地址或用户标识。

| 相对时间 | 系统行为 |
| --- | --- |
| 0 ms | 系统回收已空闲约 1800 秒的 MTP 进程，非前台分屏应用 |
| 约 32 ms | 多窗口服务收到 `onProcessDied`，调用 `refreshMultiMode` |
| 约 42–47 ms | 复查当时两侧顶层应用，左侧智能行车通过，右侧高德未通过 |
| 约 49–50 ms | 服务请求解散分屏 |
| 约 127–143 ms | `SvMultiService` 发出 `sendHomeEvent`，系统收到 `KEYCODE_HOME` |
| 约 157–185 ms | 高德转为暂停，桌面恢复到前台 |
| 约 606–614 ms | 分屏选择页面按应用请求结束 |

**为什么有时很频繁，有时又正常？** 触发检查的进程可以与地图无关。样本代码在分屏开启、能解析退出进程所属包等条件满足时继续复查。若进入名单检查分支，任意一侧不通过都会请求退出。1800 秒是本次 MTP 进程的空闲时长，不能当作分屏的倒计时。该时段未见高德、智能行车或分屏进程异常崩溃、ANR 或被杀，符合应用重新打开很快的现象。

### 下次如何区分

- 若先有进程回收，随后出现左右名单检查失败、结束分屏及 Home 事件，优先考虑上述主动退出路径。单独出现 Home 事件不足以判定原因。
- 若先出现前台应用的异常栈、ANR 或进程死亡，应独立排查应用。服务另有桌面、最近任务和全屏状态相关分支。
- 停车时对比“智能行车 + 原厂导航”和“智能行车 + 高德”。记录两侧包名、是否人为按 Home、复查结果及桌面出现的先后关系。无需主动杀进程。
- 本次没有改动多窗口管理服务。它还负责切换、任务状态与自动分屏。仅改选择器、隐藏按钮或移动高德布局，不能改变它的名单。其他三款右侧第三方应用同样不在该名单内，但没有逐一复现，不能断定它们都会退出。
