# 企业综合运营后台接口自动化与权限审计测试项目

## 一、项目简介

本项目基于 Guns Spring Boot 企业后台系统搭建本地测试环境，围绕登录认证、用户管理、角色管理、菜单权限、组织架构和登录日志等核心模块，设计接口自动化与权限审计测试方案。

项目使用 Pytest + Requests 搭建接口自动化测试工程，完成 62 条主线接口自动化用例，覆盖正常流程、异常参数、分页边界、Token 缺失、Token 无效、RBAC 权限码校验、MySQL 数据回查和登录日志审计等场景。

测试过程中结合 Postman 进行接口联调和冒烟验证，使用 MySQL 数据回查校验用户新增、用户编辑、异常新增无脏数据和登录日志落库结果，并通过 Allure 生成可视化测试报告。针对登录、用户列表、菜单树等高频接口，使用 JMeter 进行轻量级并发验证，记录平均响应时间、P90/P99、吞吐量和错误率等指标。

## 二、技术栈

- Python
- Pytest
- Requests
- Allure
- Postman
- JMeter
- MySQL
- Redis
- Spring Boot

## 三、测试范围

本项目当前覆盖以下模块：

| 模块         | 测试内容                                                                                                                                                                                                                |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 登录认证     | 正常登录、错误密码、账号为空、密码为空、Token 缺失、Token 无效、登录后访问用户首页、退出登录、退出后旧 Token 失效                                                                                                       |
| 用户管理     | 用户分页查询、关键词搜索、分页边界、超大页码、新增用户、重复账号、必填项缺失、新增后接口回查、用户详情、用户编辑、用户禁用/启用、用户绑定角色、MySQL 落库回查、异常新增不产生脏数据、普通用户无 `ADD_USER` 权限访问拦截 |
| 角色管理     | 角色列表查询、角色分页查询、基础角色校验、角色字段结构校验、角色新增、角色详情、角色编辑、未登录访问拦截、普通用户无 `ADD_ROLE` 权限访问拦截                                                                            |
| 菜单权限     | 应用菜单树查询、后台管理应用校验、核心菜单存在性校验、菜单字段结构校验、菜单关键词查询、菜单详情查询、菜单功能项分页查询、未登录访问拦截、普通用户无 `AUTH_MENU` 权限访问拦截                                           |
| 组织架构     | 组织树查询、组织分页查询、组织详情查询、组织关键词查询、组织节点字段校验、公司节点校验、未登录访问组织接口失败、普通用户无 `ADD_ORG` 权限访问拦截                                                                       |
| 登录日志     | 登录日志分页查询、登录成功记录、登录失败记录、日志类型筛选、分页边界、未登录访问拦截、MySQL 登录成功/失败日志回查                                                                                                       |
| 基础并发验证 | 使用 JMeter 对登录、用户列表、菜单树接口进行轻量级并发验证，记录 Average、P90、P99、Throughput、Error% 等指标                                                                                                           |

## 四、项目结构

```text
guns-api-tests/
├── README.md
├── requirements.txt
├── pytest.ini
├── config/
│   └── settings.yaml
├── tests/
│   ├── test_01_login.py
│   ├── test_02_user.py
│   ├── test_03_role_permission.py
│   ├── test_04_menu_permission.py
│   ├── test_05_log.py
│   └── test_06_org.py
├── utils/
│   ├── api_client.py
│   └── db_client.py
├── docs/
│   ├── test_plan.md
│   ├── test_cases.md
│   ├── bug_report.md
│   └── images/
│       ├── pytest_result.png
│       ├── allure_overview.png
│       ├── allure_cases.png
│       └── jmeter_aggregate_report.png
├── postman/
│   └── guns_backend_api_collection.json
├── jmeter/
│   └── guns_backend_basic.jmx
└── reports/
    ├── allure-results/
    └── allure-report/
```

## 五、自动化用例覆盖

| 模块     | 用例数量 | 覆盖内容                                                                                                                                                                             |
| -------- | -------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 登录认证 |    10 条 | 正常登录、异常登录、Token 缺失、Token 无效、登录态校验、退出登录、退出后旧 Token 失效                                                                                                |
| 用户管理 |    18 条 | 用户分页查询、关键词搜索、新增用户、用户详情、用户编辑、禁用/启用、用户绑定角色、重复账号、必填项为空、分页边界、接口回查、MySQL 落库回查、异常新增不产生脏数据、`ADD_USER` 权限校验 |
| 角色管理 |     9 条 | 角色列表、角色分页、基础角色校验、角色字段结构、角色新增、角色详情、角色编辑、未登录访问、`ADD_ROLE` 权限校验                                                                        |
| 菜单权限 |     9 条 | 菜单树、后台应用校验、核心菜单校验、字段结构、关键词查询、菜单详情、菜单功能项分页、未登录访问、`AUTH_MENU` 权限校验                                                                 |
| 组织架构 |     8 条 | 组织树、组织分页、组织详情、关键词查询、组织节点字段、公司节点、未登录访问、`ADD_ORG` 权限校验                                                                                       |
| 登录日志 |     8 条 | 登录日志分页、登录成功记录、登录失败记录、日志类型筛选、分页边界、未登录访问、MySQL 登录成功/失败日志回查                                                                            |
| 主线合计 |    62 条 | 覆盖企业后台核心接口功能、Token 鉴权、RBAC 权限码校验、异常参数、分页边界、MySQL 数据一致性和登录日志审计场景                                                                        |

## 六、运行方式

### 1. 安装依赖

```powershell
pip install -r requirements.txt
```

### 2. 修改配置

在 `config/settings.yaml` 中配置接口地址、管理员账号和 MySQL 连接信息。

示例：

```yaml
base_url: "http://localhost:9000"

admin:
  username: "admin"
  password: "123456"

headers:
  Content-Type: "application/json"

mysql:
  host: "127.0.0.1"
  port: 3306
  user: "root"
  password: "your_password"
  database: "your_database"
  charset: "utf8mb4"
```

### 3. 执行全部测试

```powershell
pytest .\tests -s -v
```

### 4. 生成 Allure 原始结果

```powershell
pytest .\tests -s -v --alluredir=reports\allure-results --clean-alluredir
```

### 5. 生成 Allure HTML 报告

```powershell
allure generate reports\allure-results -o reports\allure-report --clean
```

### 6. 打开 Allure 报告

```powershell
allure open reports\allure-report
```

## 七、项目亮点

1. **接口自动化覆盖较完整**：围绕登录认证、用户管理、角色管理、菜单权限、组织架构和登录日志等企业后台核心模块，完成 62 条主线接口自动化用例，并补充 3 条操作日志扩展验证用例，覆盖正常流程、异常参数、分页边界、Token 鉴权和权限码校验等场景。

2. **业务数据回查闭环**：在用户新增、用户编辑等场景中实现“接口请求 -> 业务接口查询 -> MySQL 表回查”的多层校验，验证接口响应、页面查询结果和数据库落库状态一致，避免仅依赖 HTTP 状态码判断业务正确性。

3. **异常场景脏数据校验**：针对组织关系缺失、必填参数为空、重复账号等异常新增用户场景，校验接口返回失败后 `sys_user` 表未产生脏数据，验证异常分支下的数据一致性和事务处理效果。

4. **RBAC 权限码校验覆盖**：针对 `ADD_USER`、`ADD_ROLE`、`AUTH_MENU`、`ADD_ORG` 等关键权限码设计普通用户越权访问用例，验证用户、角色、菜单、组织等后台核心管理接口的权限控制有效性。

5. **登录日志审计校验**：针对登录成功和登录失败场景，既通过 `/loginLog/page` 接口校验日志记录，也通过 MySQL `sys_login_log` 表回查确认关键登录行为可审计、可追溯。

6. **鉴权异常场景覆盖**：覆盖 Token 缺失、Token 无效、退出后旧 Token 失效、未登录访问用户/角色/菜单/组织/日志接口等场景，验证后台管理接口的登录态控制和访问拦截能力。

7. **测试产物完整**：沉淀 Pytest 自动化脚本、Postman Collection、Allure 测试报告、JMeter 脚本、测试方案、测试用例文档和缺陷记录，形成较完整的接口自动化测试项目交付物。

8. **缺陷分析与优化建议沉淀**：测试过程中发现密码错误、参数为空、Token 缺失、Token 无效、重复新增用户等异常场景存在 HTTP 状态码返回不规范的问题，并整理为空参数校验、鉴权异常处理和接口状态码语义优化建议。


## 八、测试结果截图

### Pytest 执行结果

![Pytest 执行结果](docs/images/pytest_result.png)

### Allure 报告总览

![Allure 报告总览](docs/images/allure_overview.png)

### Allure 用例列表

![Allure 用例列表](docs/images/allure_cases.png)

## 九、Postman 接口调试

本项目整理了 Postman Collection，用于核心接口联调和冒烟验证，覆盖登录认证、用户管理、角色管理、菜单权限、组织架构、登录日志以及 Token 异常鉴权场景。

Collection 路径：

```text
postman/Guns 企业后台接口测试 Collection.postman_collection.json
```

使用方式：

1. 导入 Collection。
2. 创建环境 `guns-local`。
3. 配置 `base_url=http://localhost:9000`。
4. 先执行“管理员登录”接口，自动保存 token。
5. 再执行用户、角色、菜单、组织架构、登录日志和 Token 异常接口。

## 十、JMeter 基础压测

JMeter 脚本路径：

```text
jmeter/guns_backend_basic.jmx
```

使用 JMeter 对登录、用户列表查询、菜单树查询等高频接口进行轻量级并发验证。测试配置为线程数 20、Ramp-up 5s、循环 10 次，总请求数 600 次，断言 HTTP 状态码 200。

压测结果显示：整体错误率 0%，平均响应时间约 50ms，P90 约 144ms，P99 约 199ms。用户列表接口平均响应时间约 118ms，登录接口和菜单树接口平均响应时间分别约 20ms 和 12ms。

![JMeter 聚合报告](docs/images/jmeter_aggregate_report.png)

## 十一、缺陷记录

测试过程中记录的主要问题包括：

1. 多类业务异常和鉴权失败场景返回 HTTP 500，状态码语义不够规范。
2. Token 缺失场景返回业务码 A0307，但 HTTP 状态码为 500。
3. Token 无效场景返回业务码 B0301，但 HTTP 状态码为 500。
4. 新增用户 account 为空时，接口返回数据库唯一性校验错误 A1510，错误提示偏底层，不够直观。
5. 菜单搜索接口部分场景下 menuList 返回 null，字段结构一致性有优化空间。

详细内容见：

```text
docs/bug_report.md
```
