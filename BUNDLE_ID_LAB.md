# com.apple 到底说明了什么？一次 IPA 身份声明的黑盒实验

**结论**　观察 Bundle ID 可以回答“这个包声明了什么名字”。仅凭这个名字和描述文件是否存在，无法确定作者是 Apple。即便标识符完全相同，两个包也可能来自不同的构建流程。这个查看器没有验证它们的来源。

实验对象是本仓库的 Python 命令行程序。基线为 [fa3bcfa](https://github.com/huatihui996/ios-signing-guide/commit/fa3bcfafbb9c63322d43542ae9347140486d053c)。全部输入都是临时 ZIP，只有属性列表和可选占位文件，没有可执行代码、证书或可安装的签名。没有测试 iOS 安装器、Apple 服务或第三方应用。下文的“命中”只指本地文本分类。

## 复现

Python 3.10 以上，仅标准库。在仓库根目录运行以下命令，Windows 可将 python3 换成 py -3。

~~~sh
python3 -m unittest -v test_identity
python3 -m unittest discover -v
~~~

如需检查自己有权查看的单个 IPA，运行以下命令。不会解压到磁盘，也不会执行包内代码。

~~~sh
python3 ipa_info.py --identity Example.ipa
~~~

[测试程序](test_identity.py)通过子进程调用 [查看器](ipa_info.py)，仅观察退出码、标准输出和错误流。它没有导入查看器的内部函数。矩阵的期望值由测试表逐行指定。

## 观察一　旧接口会丢失区分输入所需的信息

在基线版本上，固定其余字段，只替换 CFBundleIdentifier。下列每一行的两次 --json 输出分别完全相同。

| 输入 A（JSON 表示） | 输入 B | 旧版 bundle_id | 新版可见差异 |
| --- | --- | --- | --- |
| " com.apple.lab " | "com.apple.lab" | "com.apple.lab" | outside_charset 与 comparable，原始空格保留 |
| 42 | "42" | "42" | input_type 分别为 int 和 str |

这意味着只保存旧 JSON 的团队无法事后还原某个值原本是否带空格，或是否为整数。新模式保留解析后的原始字符串和类型。对错误类型不回显内容。这里没有取得原始 plist 字节的法证副本。

## 观察二　把名字按点分段，和判断作者是两件事

[Apple 对 CFBundleIdentifier 的定义](https://developer.apple.com/documentation/BundleResources/Information-Property-List/CFBundleIdentifier)说明了字符范围及大小写规则。本实验先检查 ASCII 字符范围，再拒绝空分段，最后比较前两个完整分段。拒绝空分段是本工具的保守约定。comparable 只表示能进入比较，不能据此判断 Apple 是否允许注册或安装。

| 代表输入 | state | namespace |
| --- | --- | --- |
| com.apple | comparable | root |
| COM.Apple.Lab | comparable | descendant |
| com.apple.lab.widget | comparable | descendant |
| com.appledemo.lab、com.apple-lab | comparable | other |
| org.lab.com.apple | comparable | other |
| com.apple..lab | empty_segment | unclassified |
| 字段未提供 | missing | unclassified |

在 13 个字符串样本中，将 root 与 descendant 合并为正类，其他情况均不应命中。以下计数可用 test_prefix_baselines 复算。

| 规则 | 误命中 | 漏命中 |
| --- | ---: | ---: |
| 原文 startswith("com.apple") | 5 | 1 |
| 小写后 startswith("com.apple.") | 3 | 1 |
| 新模式的字符与分段检查 | 0 | 0 |

第一条规则漏掉大小写变化，第二条规则漏掉根名称。两条都会接收部分不能参与比较的输入。这是特意挑选的边界样本，不能用来估计真实世界的错误率，更不能用来计算签名识别准确率。

## 观察三　改变容器，结论应该怎样变？

15 种输入 × XML 与二进制 plist × 有无描述文件占位符，共 60 次独立 CLI 调用。Windows、Python 3.12.10 实测全部符合预期。矩阵之外另测主包和扩展、多个主包、双文件参数、旧接口信息折叠与前缀基线。

- 同一声明从 XML 改成二进制，报告保持一致。
- 加入仅含 fixture only 字样的 embedded.mobileprovision，只有 profile_present 从 false 变为 true。该字段仅报告同名条目存在。
- 给普通主包放入一个带 com.apple.lab 声明的扩展，主包分类保持 other。扩展没有被单独验证。
- 存在两份主应用 Info.plist 时，进程返回 2，不输出身份报告。单包的退出码 0 仅代表读取完成，必须继续查看 state。
- 全部 60 份报告都包含 signature_check = not_performed 和 apple_authorship = undetermined。这两个值是刻意固定的能力边界，不能当成 60 次签名验证结果。

## 交付评审时应当看哪些证据？

| 要回答的问题 | 证据来源 | 本工具能否回答 |
| --- | --- | --- |
| 主包声称使用哪个 ID？ | Info.plist 中的 CFBundleIdentifier | 能，保留声明 |
| 签名授权覆盖哪个应用？ | 经验证的签名权限和适用描述文件中的 application-identifier | 不能 |
| 是否满足组织的发布身份策略？ | 可信平台的验证结果、预期发布方和授权清单 | 不能 |
| 当前设备能否安装或访问某功能？ | 对应分发方式与授权测试设备上的实际验收 | 不能 |

特别容易混淆的是 App ID Prefix 与域名分段。前者出现在签名相关的应用标识符里，和 com.apple 这段文本含义不同。历史项目的 App ID Prefix 也未必等于 Team ID。参见 [Apple QA1879](https://developer.apple.com/library/archive/qa/qa1879/_index.html)、[TN3125](https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles) 和 [Apple 平台代码签名流程](https://support.apple.com/guide/security/sec7c917bf14/web)。

给自动化验收流程的建议是单独保存声明、签名验证状态和最终授权结果。若业务要求验证发布方，缺少可信验证结果时应停在待核验状态。不要把本工具的 namespace、profile_present 或进程成功退出接到授权开关上。
