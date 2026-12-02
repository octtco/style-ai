# AI 个人风格分析与效果图

这一目录保存 MVP 的产品契约和验证用假数据。

核心概念：

- `StyleProfile`：从用户照片中提取的当前特征，不是审美结论。
- `StyleDirection`：可复用的风格方向模板，例如“韩系 Clean”。
- `StylePlan`：根据某个用户的特征，从组件候选中动态组合出的最终造型。

因此，8 个风格方向不会直接等于 8 个固定造型。一次结果只选择 4 个方向，并为每个方向生成一套个性化组件组合。

## 文件

- `schemas/style-profile.schema.json`：视觉分析输出契约。
- `schemas/style-plan.schema.json`：推荐结果和最终造型契约。
- `catalog/style-directions.yaml`：8 个风格方向模板。
- `demo/fake-result.json`：不调用 AI 的结果页假数据。
- `demo/flow.md`：假数据 Demo 的页面和状态流转。

## 当前边界

这是验证阶段的产品设计产物。真实用户原话、付费行为和生成成本尚未验证，不能据此进入正式产品开发。
