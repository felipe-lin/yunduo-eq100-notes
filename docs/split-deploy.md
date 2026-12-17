# 分屏 APK 的签名、管理员 ADB 推送和回退

仅记录宝骏云朵 460 Max 灵犀版（EQ100），车机版本 **802-3**、Android 9、LingOS 4.8.2 这一个样本。[左右清单与分隔线的修改](split.md) · [工程模式与隐私](engineering.md)

**先辨认车上正在用的版本。** 这台车在本次改动前已使用独立签名、独立 UID 的分屏版本。它仍位于系统目录，不能套用到仍使用原厂系统共享 UID 的车辆。以下只讨论已合法获得维护权限的自有设备。停车挂 P 挡，确保可暂停使用车机，有可靠的恢复途径再考虑系统文件操作。只有一条不稳定的无线连接时，先做只读检查。

## 签名与共享身份

之前口头说的 “Android.system” 指向 `AndroidManifest.xml` 根节点上的 **`android:sharedUserId="android.uid.system"`**。这里有四件独立的事。

| 检查项 | 影响 |
| --- | --- |
| 包名 `com.sgmw.lingos.splitscreen` | 系统按包名识别应用，改包名会影响原厂调用 |
| `android:sharedUserId` | 申请共享 Linux UID，要求与同组应用证书兼容 |
| `android:persistent="true"` | 本车的常驻应用触发了普通更新限制 |
| 系统目录、文件权限和安全标签 | 决定系统能否读取文件，不能替代 APK 证书或共享 UID |

### 这个字段当时到底改了没有

| 本车版本 | 系统共享 UID | 证书关系 | 左 / 右项数 |
| --- | --- | --- | --- |
| 最早的历史备份 | 有 | 与本机平台证书一致 | 4 / 3 |
| 第二份历史备份 | 无 | 与操作前版本一致 | 2 / 6 |
| 本次改动前实际使用的包 | 无 | 与本次新版一致 | 5 / 7 |
| 本次去按钮版 | 无 | 与改动前版本一致 | 4 / 7 |

最早的历史包根节点带有该属性。独立 UID 版的差异是**根节点不再声明这个属性**，没有把它改名为 `android.system`，也没有把值改成空字符串。四个版本都保留常驻声明。

**本次没改清单。** 在用包早已没有共享 UID，改动前后 `AndroidManifest.xml` 的 SHA-256 完全一致。不要对仍使用原厂共享 UID 的在用包直接删除此项重签覆盖。移除声明会改变身份要求，无法保留原有共享权限，也不保证旧数据、系统调用或下次启动兼容。若当前包仍声明系统共享身份、缺少兼容签名或无法确认恢复方式，停止在核对阶段。[安卓清单的共享 UID 说明](https://developer.android.com/guide/topics/manifest/manifest-element#uid)

`adb push` 只传文件。即使传输成功，也不表示包管理器会接受它。普通安装器在本车拒绝更新，返回 `INSTALL_FAILED_INVALID_APK`，具体原因是 `Persistent apps are not updateable`。这是 [Android 9 包管理器对常驻应用的检查](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-9.0.0_r1/services/core/java/com/android/server/pm/PackageManagerService.java#L16074-L16078)。反复重签不能解决这一条报错。

## 备份和打包

以下为便于复核而整理的 PowerShell 示例，文件名和暂存名为示例值。请在仓库以外的独立工作目录执行，目录中不要已有同名文件。不保存或分享设备序列号、调试地址和命令输出。

1. 通过厂商允许的调试入口连接。使用 `adb devices` 在本机确认目标状态为 `device`。多台设备时，所有命令都用 `-s` 指定同一台。
2. 查询实际安装位置，核对系统返回的生效路径。若在 `/data/app`、路径不同或有多个 APK，不能套用本节的单文件操作。
3. 备份在用文件，核对两端 SHA-256，另存好已有历史版本。确认备份能读、能验签且能在需要时恢复，再制作修改副本。

```powershell
$serial = Read-Host '输入本次已授权设备的完整序列号'
$pkg = 'com.sgmw.lingos.splitscreen'
$live = '/system/priv-app/SGMWSplitScreen/SGMWSplitScreen.apk'
$paths = @(adb -s $serial shell pm path $pkg)
if ($LASTEXITCODE -ne 0 -or $paths.Count -ne 1 -or $paths[0].Trim() -ne "package:$live") {
    throw '实际安装路径不符，停止'
}
adb -s $serial shell ls -lZ $live
adb -s $serial shell sha256sum $live
if (Test-Path -LiteralPath '.\Current.apk') { throw '请使用新的备份目录' }
adb -s $serial pull $live .\Current.apk
if ($LASTEXITCODE -ne 0) { throw '备份失败' }
Get-FileHash -Algorithm SHA256 -LiteralPath '.\Current.apk'
```

对个人工作副本修改后，保持 JSON 在 APK 的 `assets/` 根层次。资源 XML 和 DEX 需要正确重建，不能把纯文本 XML 改名塞进编译资源。签名之前做 ZIP 对齐，签名后不要再改包。使用自己有权使用且与在用版本匹配的签名密钥，公钥证书不能用来签名。样车使用的通用测试证书无法证明软件来源。参见 [APK 签名与校验](https://developer.android.com/tools/apksigner)。

下面的命令需要 Android SDK Build Tools。对两份包分别比较包名、版本、共享 UID、常驻声明和完整的签名证书 SHA-256。检查输出时不要只凭文件名或证书显示名称判断。

```powershell
foreach ($apk in @('.\Current.apk', '.\Candidate.apk')) {
    apksigner verify --verbose --print-certs --min-sdk-version 28 --max-sdk-version 28 $apk
    if ($LASTEXITCODE -ne 0) { throw 'APK 验签失败' }
    aapt2 dump xmltree --file AndroidManifest.xml $apk |
        Select-String 'package=|versionCode|versionName|sharedUserId|persistent'
    if ($LASTEXITCODE -ne 0) { throw '清单读取失败' }
}
```

还可以用仓库中的 [check_apks.py](../tools/check_apks.py) 在本地比较两份 APK。本次只见 `assets/host_screen_apps.json`、`res/ci.xml`、`classes.dex` 三项非签名内容变化。只改清单的版本不应照抄这个差异集合。发现额外变化时先解释原因。

## 管理员 ADB 推送

**第一阶段，传至临时位置。** 这一步不会替换系统程序。普通调试下通常就能完成，和管理员权限是两件事。确认上一步已经通过，并使用同一 PowerShell 会话。

```powershell
$stage = '/data/local/tmp/eq100-split-' + [guid]::NewGuid().ToString('N') + '.stage'
$candidate = (Get-FileHash -Algorithm SHA256 -LiteralPath '.\Candidate.apk').Hash
adb -s $serial push .\Candidate.apk $stage
if ($LASTEXITCODE -ne 0) { throw '暂存失败' }
$remote = adb -s $serial shell sha256sum $stage
if ($LASTEXITCODE -ne 0 -or (($remote -split '\s+')[0] -ne $candidate)) {
    throw '暂存内容不一致，停止'
}
adb -s $serial shell id -u
```

**第二阶段，仅在原厂允许写入的维护环境中替换。** 样车通过已授权的 Wi-Fi ADB 暂时进入管理员调试，连接曾短暂中断。重新连接后再次核对设备、`id -u`、原包路径和摘要。普通 shell 的 UID 为 2000，管理员为 0。UID 为 0 也不等于分区可写。示例中的 `$stage` 是电脑端 PowerShell 变量，进入单独的交互式设备 shell 后不会自动存在。

本车的维护顺序如下。各车固件允许的挂载和恢复操作可能不同，以下是操作记录，不提供对未知固件强制改写的批处理。

1. 查看 `adb -s $serial shell cat /proc/mounts`。样车系统文件位于根挂载点 `/`，平时只读。仅在固件原生支持、能恢复原挂载状态时使用其管理员维护流程临时允许写入。若系统拒绝、要求关闭校验或需要解锁，停止，不应更改启动安全策略。[Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot)
2. 在应用目录内另存本次在用文件为独立的非 APK 后缀备份，与电脑端 `Current.apk` 比对。原先的 `.bak` 和 `.bak2` 都保留。不要清空应用目录，不要覆盖历史备份。
3. 把已验签、已核对摘要的暂存文件复制到目标 APK **同一目录**的新临时文件，使用非 APK 后缀。核对所有者、组、模式、SELinux 上下文和文件摘要。本样本为 `root:root`、`0644`、`u:object_r:system_file:s0`。其他版本必须以操作前实测值为准。
4. 仅在所有核对通过后，用同一文件系统的重命名替换单个 `SGMWSplitScreen.apk`，保留目录和其他文件。不要直接跨分区移动暂存包覆盖生效文件。先核对新文件和备份，再恢复只读挂载与普通调试。出现失败也要确认已恢复挂载状态。
5. 重连普通调试并回读。只有回读与目标包一致、系统已恢复只读、备份仍完整时，才由车主决定何时停车重启。本次没有清空应用数据或自动重启。

```powershell
adb -s $serial shell id -u
adb -s $serial shell cat /proc/mounts
adb -s $serial shell ls -lZ $live
$activeHash = adb -s $serial shell sha256sum $live
if ($LASTEXITCODE -ne 0 -or (($activeHash -split '\s+')[0] -ne $candidate)) {
    throw '生效路径内容不符，请勿重启'
}
```

**第三阶段，重启后复查。** 更新文件时旧进程可能仍在运行。重新核对 `pm path`、签名、实际加载版本和哈希，检查左右清单、细线、按钮区域触摸和返回桌面。确认成功后只清理本次创建的暂存文件。退出维护模式，关闭不再需要的调试。

## 回退依据

如果新包无法识别、错误地改变身份或分屏异常，停止进一步尝试。能够使用原授权维护通道时，以操作前核验过的 `Current.apk` 为回退源，按上述同目录暂存、元数据核对、单文件替换、恢复只读和回读顺序恢复。不要把最早的原厂历史包当成本次直接回退包。若不能可靠连回，使用厂商恢复渠道。

[ADB 文件传输文档](https://developer.android.com/tools/adb#copyfiles) · [车友分屏案例](https://github.com/shilapi/YunduoApkModify) · [本车运行中退回桌面的原因](split.md#一次主动退出)
