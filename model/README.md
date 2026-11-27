# Qwen2.5 1.5B 小组推理服务

模型为 `Qwen/Qwen2.5-1.5B-Instruct`，使用 PyTorch 与 Transformers 在本机运行。组员电脑只需发送 HTTP 请求，不需要下载模型。每个请求生成一个候选回答；少样本、自检和投票由各成员客户端组织。

本机正式配置为 **AMD Radeon RX 9060 XT、BF16、PyTorch 2.9.1+rocm7.2.1、Transformers 4.57.6**。部署试跑中 FP16 曾出现异常重复字符，因此当前固定为模型原生 BF16；启动时检查 logits 是否有限，再进行预热。不要在同一组正式对照中混用精度。

部署检查通过了认证、两种接口、固定种子重复和两次并发调用。5 道自编简单选择题中有 1 道答错，原始输出全部保留在 `deployment_check.json`；这只是功能试跑，不能作为 C-Eval 成绩或模型整体能力结论。

## 远程访问方式

当前接口地址与密钥由负责人私下提供，使用最近通过 `/health` 检查的地址。[项目首页的快速开始](../README.md#1-快速开始)提供 Windows、macOS 配置与调用命令。主机启动并验证隧道后会把最新地址写到本机 `remote_url.txt`。下文的 `<当前远程域名>` 请替换为该地址的域名。

- 远程接口文档：`https://<当前远程域名>/docs`，点击 **Authorize** 后填入 API Key。
- 远程健康检查：`https://<当前远程域名>/health`，无需密钥，返回 `ready` 表示连通。
- 实验接口：`POST /generate`，推荐用于课程实验。
- 项目脚本使用 `POST /generate/reliable` 恢复断线结果。相同调用编号和参数可以取回已记录的回答。调用编号相同但参数有变化时返回 HTTP 409。
- 兼容聊天接口：`POST /v1/chat/completions`；客户端 base URL 为 `https://<当前远程域名>/v1`。
- 模型列表：`GET /v1/models`；实际环境信息：`GET /info`。
- 本机仍可使用 `http://127.0.0.1:8000`。

密钥保存在本目录 `.api_key`，由主机负责人私下发给组员。请求头为 `Authorization: Bearer <API_KEY>`。密钥不放入组员压缩包、仓库或实验记录。

远程请求经 Cloudflare HTTPS 隧道转发到本机，模型仍在 RX 9060 XT 上计算。此方式不需要路由器端口映射，也无需之前未成功创建的 Windows 入站防火墙规则；仅模型文件下载后可离线，本次远程访问本身需要联网。

这是用于小组开发与测试的 Quick Tunnel：没有可用性保证，重新创建隧道会更换域名。主机与隧道进程须保持运行。需要长期固定域名时，应改为绑定账号和域名的命名隧道。来源：[Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)。

## 一键启动远程服务

双击 `启动远程接口.cmd`，脚本会先检查/启动模型，再建立远程入口。运行后读取 `remote_url.txt`，将新地址告知组员。新域名可能需要短暂等待才能解析；以健康检查通过为准。

`停止远程入口.cmd` 只关闭公网入口，不停止模型；释放模型占用时，再运行 `停止接口.cmd`。重启电脑后需要重新启动服务，未设置开机自启。请保持电脑开机、联网且不休眠。

组员解压 `组员调用包.zip`，客户端自动读取包中的 `api_url.txt`。隧道重建后，负责人发送新的 URL，组员更新该文本文件即可，也可用 `CEVAL_API_URL` 环境变量覆盖。

## 主机启动与停止

仅启动本机模型，可双击 `启动接口.cmd`，或在此目录的 PowerShell 中运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_server.ps1
```

服务在后台运行，加载模型并预热后才能接收请求。无需保持终端窗口打开，但主机必须保持开机、联网且不休眠。未设置开机自动启动，重启电脑后需再次运行启动脚本。

停止前确认全组没有运行中的实验：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\stop_server.ps1
```

以下仅供可选的局域网直连使用，**当前 HTTPS 隧道不需要执行**。若局域网直连被 Windows 防火墙阻止，可在管理员 PowerShell 中运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\enable_lan.ps1
```

该脚本仅为本目录 Python 的 TCP 8000 端口放行本地子网，不关闭防火墙。校园网隔离、跨网段或路由限制需要单独排查。

## 组员最小调用示例

组员复制 `client_example.py`，安装自己的 Python 即可；示例仅使用标准库。

```powershell
$env:CEVAL_API_URL = 'https://<当前远程域名>'
$env:CEVAL_API_KEY = '填写负责人私下提供的密钥'
python client_example.py
```

实验请求的 JSON 示例：

```json
{
  "run_id": "member-B-fewshot-3",
  "sample_id": "subject-001",
  "call_id": "candidate-1",
  "messages": [
    {"role": "system", "content": "请回答选择题，最后一行输出：答案：X。"},
    {"role": "user", "content": "中国的首都是哪里？A.北京 B.上海 C.广州 D.深圳"}
  ],
  "generation_config": {
    "max_new_tokens": 256,
    "do_sample": false,
    "temperature": 0.7,
    "top_p": 0.9,
    "top_k": 50,
    "repetition_penalty": 1.0
  },
  "seed": 42
}
```

`do_sample=false` 时使用贪心生成，温度、top_p、top_k 不参与采样，响应中显示为 null。投票实验设为 true，并为不同候选明确指定不同 seed。不要把待评测题的参考答案发给模型。

响应含 `raw_text`、输入/输出 token 数、截断标记、实际生效参数与种子、模型版本、推理时间、服务处理时间和排队时间。最终答案解析、投票及与参考答案的比较在客户端完成。

如果使用兼容 OpenAI 的客户端，设置 `base_url=https://<当前远程域名>/v1`、模型名 `Qwen2.5-1.5B-Instruct` 和本地 API Key。支持 `messages/temperature/top_p/max_tokens/seed`；暂不支持流式、工具调用、图像或单请求多候选，非支持字段会明确报错。

## 实验一致性

1. 服务端加载一次模型，统一应用一次对话模板；返回内容只包含新生成文本。
2. 同一时间只执行一个推理请求，最多接收 16 个执行中或等待中的请求。正式实验建议按成员预约时段，避免排队改变用户感知耗时。
3. 固定模型、精度、设备、聊天模板和公共评分脚本；在 `run_id` 中区分成员与配置。每题每轮记录 `call_id` 和 seed。
4. 基线、提示、少样本每题调用一次；自检两次；三次投票调用三次。自检、投票保存并累计所有调用的输出和成本，不只保存最终一次。
5. `server_duration_seconds` 包含本请求的分词、搬运、生成和解码，不含排队、网络、模型加载与预热；`inference_seconds` 是 GPU 同步后的生成耗时。客户端示例另外记录包含网络与排队的总耗时。
6. 输入与请求输出上限之和最多 8192 token，单次输出最多 1024 token。输入过长会拒绝，不会悄悄截断。输出达到上限会标记截断，仍应保留并评分。
7. HTTP 429 表示队列满，503 表示等待超时且未开始推理，500 表示推理故障。记录异常并按全组统一规则处理；不要丢题或只重跑答错题。客户端超时后服务端可能已生成，应先检查日志再决定是否重试。
8. 固定 seed 可用于复现，但跨设备或软件版本不承诺逐位相同。切换设备或更新配置后，相关正式对照应统一重跑。

## 文件与记录

- `Qwen2.5-1.5B-Instruct/`：模型权重、分词器与配置。
- `server_config.json`：服务端固定设置，修改后重启生效。
- `model_manifest.json`：官方仓库 revision 与逐文件 SHA-256；大权重通过 Qwen 官方魔搭仓库获取并与 Hugging Face LFS 哈希核对。
- `runtime_info.json`：成功加载时记录实际模型、设备、精度、依赖及模板/服务代码哈希。
- `requirements.lock.txt`：本服务的固定依赖版本。
- `logs/server.stderr.log`：启动与运行诊断；`logs/server.stdout.log`：标准输出。
- `logs/requests-日期.jsonl`：完整请求、模板化输入、原始输出与元数据，不含 API Key；日期采用 UTC。
- `test_server.py`：认证、参数校验、日志、接口映射和取消请求时串行推理的测试。
- `remote_check.json`：经公网 HTTPS 验证健康检查、拒绝无密钥请求及两种生成接口的结果。
- `deployment_check.json`：本次部署的真实接口测试记录。仅为部署试跑，不是 C-Eval 正式评测成绩。

代码可由小组纳入 Git；`.gitignore` 已排除运行环境、权重、密钥和日志。正式实验仍需记录小组仓库的 commit hash。请注明本服务代码使用了 AI 编程辅助，并由成员理解和维护。

来源：[Qwen 官方模型](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)、[Qwen 官方魔搭镜像](https://modelscope.cn/models/Qwen/Qwen2.5-1.5B-Instruct)、[AMD Windows PyTorch 安装说明](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/install/installrad/windows/install-pytorch.html)。

远程实验建议轮流执行并控制单次输出长度。隧道可能先于客户端超时；收到超时不要自动重复提交，应先按 run_id/sample_id/call_id 核查服务端日志。记录服务端推理耗时与客户端总耗时，区分模型成本和网络/排队开销。
