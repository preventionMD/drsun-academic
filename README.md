# Chenyu Sun Academic Website V3.0

Cloudflare Pages + GitHub Actions，月度自动更新。无需 Netlify、Workers 或付费 API。

## 1. GitHub
登录 https://github.com/new ，Owner 选 preventionMD（如可用），仓库名 chenyu-sun-academic，Public，创建空仓库。若已有同名仓库，建议新建 chenyu-sun-academic-v3。将本 ZIP 解压后的全部文件和目录上传至仓库根目录。特别确认隐藏目录 .github/workflows/sync.yml 已上传。网页端若无法上传隐藏目录，用 Add file > Create new file，文件名输入 .github/workflows/sync.yml，再粘贴本包同名文件的全部内容。默认分支 main。

## 2. Actions
Settings > Actions > General，允许 Actions；Workflow permissions 选 Read and write permissions（如可选），保存。Actions > Sync academic publications > Run workflow > main > Run workflow。若失败，点开日志。无需配置密钥即可尝试公开 API；NCBI_EMAIL、NCBI_API_KEY 为可选 repository secrets。每月1日 10:17 UTC 自动运行（明州夏令时05:17、冬令时04:17），可能延迟。工作流成功或部分失败都会保存状态和旧数据，全部失败时任务标红。

## 3. Cloudflare
登录 https://dash.cloudflare.com/ ，进入 Workers & Pages，Create application > Pages > Connect to Git（界面名称可能变化）。选择 GitHub，授权指定仓库。项目名 chenyusun（若不可用换 chenyusunmd），Production branch main，Framework preset None，Build command 留空，Build output directory public，Root directory 留空。Save and Deploy。访问实际分配的 pages.dev 地址。

## 4. 验证
打开站点检查双语、论文搜索、年份、类型、CSV、同步日期。访问 https://你的项目.pages.dev/publications.json 确认返回 JSON。GitHub Actions 手动运行后，检查提交记录、Cloudflare Deployments 和网页同步时间。不要选择 Direct Upload，否则不会随 GitHub 自动部署。

## 5. 维护
每月检查 Actions 和 Cloudflare 部署是否成功。GitHub 公共仓库连续60天无活动可能停用定时工作流；月度成功提交通常可维持活动，但仍需检查。若被停用，在 Actions 页面重新启用并手动运行。data/review.json 是待核实候选，不是本人论文；不部署到网站，但公开仓库中可见。核实后将 PMID/DOI 加入 config.json 的 approved_pmids/approved_dois；误收录加入 excluded_pmids/excluded_dois。职业资料手动编辑 public/index.html。LinkedIn/Doximity 不自动抓取。Crossref 指标只覆盖部分成果。免费计划有构建等限制，政策可能变化。

## 6. 文件
public/ 是唯一部署目录；data/ 保存同步缓存与候选；sync.py 是抓取脚本；config.json 是身份核验配置；.github/workflows/sync.yml 是定时任务。原有论文快照保留。可运行 python -m unittest test_sync 验证合并规则；本地预览 python -m http.server 8000 --directory public。
