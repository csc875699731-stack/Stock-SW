# Finance 项目

## 📌 项目概览

Finance 是一个金融相关的应用项目，采用结构化的工作区管理方式，为团队协作和后续维护提供清晰的组织框架。

---

## 🏗️ 项目结构

```
Finance/
├── docs/                    # 📋 产品文档
│   ├── PRD.md              # 产品需求文档
│   ├── CHANGELOG.md        # 版本更新日志
│   └── API.md              # 接口文档
├── assets/                 # 🎨 资源文件
│   ├── design/             # 设计稿和UI参考
│   ├── bug/                # 测试报错截图
│   └── reference/          # 参考图和灵感
├── notes/                  # 📚 开发笔记
│   ├── troubleshooting.md  # 问题排查记录
│   └── solutions.md        # 技术方案总结
├── code/                   # 💻 项目代码（核心）
│   ├── src/
│   ├── tests/
│   ├── package.json
│   └── tsconfig.json
├── README.md               # 本文件
├── AGENTS.md               # AI 开发指南
└── .gitignore              # Git 忽略配置
```

---

## 🚀 快速开始

### 前置要求
- Node.js (v14+)
- npm 或 yarn
- [根据实际项目添加]

### 安装依赖

```bash
cd code
npm install
```

### 开发模式

```bash
cd code
npm run dev
```

### 构建生产

```bash
cd code
npm run build
```

---

## 📖 文档导航

- **[AGENTS.md](./AGENTS.md)** - AI 助手开发指南（重要！新开发者必读）
- **[docs/PRD.md](./docs/PRD.md)** - 产品需求文档
- **[docs/CHANGELOG.md](./docs/CHANGELOG.md)** - 版本更新记录
- **[notes/troubleshooting.md](./notes/troubleshooting.md)** - 常见问题解决方案

---

## 💡 核心开发规则

✅ **必须做**：
- 所有代码存放在 `code/` 目录
- 所有文档存放在 `docs/` 目录
- 设计素材存放在 `assets/` 对应子目录
- 遇到问题时在 `notes/` 记录解决方案

❌ **禁止做**：
- 代码引用 `docs/` 或 `notes/` 的文件
- 代码硬编码资源路径
- 在代码目录外编写业务代码

> 详细规则请查看 [AGENTS.md](./AGENTS.md)

---

## 👥 团队协作

### 提交代码前清单
- [ ] 代码在 `code/` 目录中
- [ ] 通过本地测试
- [ ] 在 `notes/` 中记录新发现或难点
- [ ] 更新 `docs/CHANGELOG.md`（重大变更）

### 报告 Bug
1. 保存错误截图到 `assets/bug/`
2. 在 issue 中描述复现步骤
3. 修复后在 `notes/` 中更新常见问题库

---

## 📊 项目统计

| 类别 | 描述 |
|------|------|
| **项目类型** | 金融应用 |
| **主要语言** | [待定] |
| **技术栈** | [待定] |
| **开发状态** | 🟡 初期阶段 |

---

## 🔗 相关链接

- [项目 Wiki](./docs/) - 所有文档汇总
- [问题追踪](./notes/) - 已知问题和解决方案
- [设计资源](./assets/design/) - UI 和设计参考

---

## 📞 联系方式

[根据实际项目添加联系方式]

---

## 📄 许可证

[根据项目实际选择适当的许可证]

---

## 🎯 后续任务

1. [ ] 完善 `docs/PRD.md`
2. [ ] 建立初始代码框架
3. [ ] 编写 API 文档
4. [ ] 设置持续集成（CI/CD）
5. [ ] 完成第一版发布

---

**最后更新**：2026年5月31日  
**维护者**：[团队名称]

> 📌 新开发者必读：请务必先阅读 [AGENTS.md](./AGENTS.md) 了解项目结构和开发规范
