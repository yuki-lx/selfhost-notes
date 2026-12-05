# 把本地项目公开前：脱敏流程

代码公开容易，撤回难（fork、缓存、镜像）。所以发布前跑一遍脚本，而不是靠眼睛。

## 流程

```bash
# 1. 只拷贝要发布的东西，别原地 git init
mkdir -p staging/<repo> && cp -r 项目/{src,docs,README.md} staging/<repo>/

# 2. 脱敏
python3 scrub.py staging/<repo>

# 3. 补 LICENSE / .gitignore，单提交
cd staging/<repo> && git init -q && git add -A && git commit -m "init"

# 4. 建库并推送（远程用 token，推完把 remote 换回干净 URL）
```

## `scrub.py` 查什么

- 凭据形态：GitHub token、`sk-`、`AKIA`、私钥块、`?token=<长串>`
- 网络身份：非白名单公网 IP、`.onion` 地址、`age` 密文头、邮箱
- 本机痕迹：`/root/`、`/home/<user>/`、个人目录 (scrub-allow 放行的示例行)
- 文件名黑名单：`id_rsa`、`*.pem`、`*.key`、`*.age`、`subscriptions.txt`、`.env`
- 大文件（>5 MB 的非源码）
- git 历史提交数 > 1（旧提交里可能留着已删的秘密）

用法：`python3 scrub.py <目录>...`，或用 `--all` 扫同级的 `repos*/` 全部子目录。
有问题就非零退出，可以直接挡在推送脚本前面。

## 已经踩过的两个真事

1. **删了文件不等于删了历史**：脚本里出现过凭据路径，改成环境变量后，
   旧提交仍能 `git show` 出来 —— 只能重写成单提交再 force push
2. **`logit-probe` 那类实验脚本最容易带凭据**：读 `/root/.dsh/.credentials.yaml` <!-- scrub-allow -->
   改 `os.environ["DEEPSEEK_API_KEY"]`，两行的事，别赌没人看

## 不该公开的东西

- 密钥、token、订阅链接、`.onion` 私钥
- 别人的版权素材（漫画页、游戏资源包）
- 内网拓扑、真实 IP / 域名 / 主机名
- 对第三方站点的安全评估（换成脱敏的方法论再发）
