---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-data-access'
tags: ["EA"]
---

# 数据访问之 Sharing Rules｜把记录共享转化为可查询的数据

在 [ABAC](ea-permission-abac.md) 中，我们把访问条件抽象为策略。但管理员要求“把华东地区的项目共享给交付组”时，如果每次查询都遍历规则、匹配记录、展开组织成员，计算成本很快就会增加。

另一种思路是，在规则或数据变化时提前计算部分共享关系。查询时读取这些结果，回答谁对哪条记录具备什么能力。授权问题的一部分转化成了数据维护问题。

Salesforce 公开文档展示了共享表与组维护数据参与访问计算的方式。本文先解释公开机制，再给出自己的简化方案，两者不代表同一实现。

## 1. 共享属于记录访问的一层

Salesforce 区分对象及字段访问与记录访问：前者决定可以操作什么对象、看到哪些字段；后者决定可以接触哪些记录。组织默认访问提供基线，角色层级、共享规则、团队、手动共享等机制进一步开放访问。View All、Modify All 等对象级能力还有特殊语义。[官方记录访问说明](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-intro.html)

所以“共享给交付组”不能解释成“绕过一切检查”。自己的系统可以先检查租户边界、主体状态和对象能力，再计算记录访问，最后应用字段及其他强制限制。

共享规则用于扩大记录访问，限制访问还有独立的 restriction rules 等机制，不能混成一种规则。角色层级和具体对象的继承行为也有产品边界，不能直接等同部门树。[平台共享架构](https://architect.salesforce.com/docs/architect/fundamentals/guide/platform-sharing-architecture.html)

这里不沿用旧草稿中的版本和数量限制，它们不影响设计推导，也可能随产品变化。

## 2. 从公开机制到简化模型

Salesforce 文档中的共享行包含记录、用户或组、访问级别和共享原因。记录查询会结合对象记录、共享数据与组维护数据。共享给组、单独维护成员，可以减少为每个用户复制共享行的需要。[共享行说明](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-entity.html)、[访问计算说明](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-arch.html)

下面的图和表是本文的设计示例，不描述 Salesforce 当前的物理实现。

[![规则生成带来源的共享条目，用户通过组成员关系获得访问；撤销一个来源时保留其他来源](media/ea-sharing.svg)](media/ea-sharing.svg)

```text
access_group(tenant_id, group_id, name)
group_member(tenant_id, group_id, member_id)
record_share(
  tenant_id, object_id, record_id,
  grantee_type, grantee_id, access_level,
  source_type, source_id, source_version
)
```

第一版可以只支持直接用户和不嵌套的组。组嵌套会增加循环检测、传递关系维护及更新成本。所有唯一约束和关联查询均需包含正确的租户范围。

## 3. 共享来源为什么必须保留

假设任务 T1 对交付组存在两条授权：地区规则授予只读，管理员手动授予编辑。删除地区规则后，交付组仍应保有编辑权。

| 记录 | 主体 | 能力 | 来源 |
| --- | --- | --- | --- |
| T1 | 交付组 | read | rule:region-east |
| T1 | 交付组 | edit | manual:share-17 |

如果只保留“交付组可以编辑 T1”的最终结果，撤权时很难知道该删什么。应保留来源明细，按来源撤销，有效访问结果则运行时合并或单独汇总。汇总必须能从明细重建。

在仅有 `read < edit` 且编辑包含读取的模型中，可以取最大等级。加入删除、转移所有者、再共享等能力后，它们未必有线性大小关系，更适合显式能力集合，不能全部编码成数字后取最大值。

## 4. 共享数据如何形成查询范围

下面片段只展示记录读取范围，外层仍要检查成员、对象及字段权限：

```sql
SELECT r.id, r.title
FROM task r
WHERE r.tenant_id = :tenant_id
  AND r.is_deleted = false
  AND (
    r.owner_member_id = :member_id
    OR EXISTS (
      SELECT 1 FROM record_share s
      WHERE s.tenant_id = r.tenant_id
        AND s.object_id = :task_object_id
        AND s.record_id = r.id
        AND s.access_level IN ('read', 'edit')
        AND (
          (s.grantee_type = 'member' AND s.grantee_id = :member_id)
          OR (s.grantee_type = 'group' AND EXISTS (
            SELECT 1 FROM group_member gm
            WHERE gm.tenant_id = s.tenant_id
              AND gm.group_id = s.grantee_id
              AND gm.member_id = :member_id
          ))
        )
    )
  )
ORDER BY r.id
LIMIT :page_size;
```

`member_id` 和 `tenant_id` 来自已验证的上下文。这个教学片段还没有加入规则版本切换和强制拒绝条件；实际实现必须与后文的撤权方案结合。

使用 `EXISTS` 可以避免多条授权来源导致任务重复，有利于保持分页语义。索引需要分别考虑从主体找记录、从记录检查访问，以及从成员找组。拥有者与共享条件的 `OR` 代价过高时，可以比较分支查询后去重的执行计划。

实时计算适合规则少、规模有限的系统；物化共享适合读取多、规则相对稳定的场景；混合方案把结构性访问预计算，把会话条件和敏感动作交给即时策略。

## 5. 变化与重算才是难点

成员加入组，如果查询读取当前组关系，可能不必修改共享行；若预先展开到用户，则需要批量修改。规则条件、记录属性和所有者变化，可能影响共享条目本身。优化读取通常会增加变更维护的责任。

规则发布可以采用“计算新版本 → 校验 → 切换生效版本 → 回收旧版本”。消费者要校验版本，不能让旧任务在切换后继续写出有效授权。来源唯一键、事件去重和确定性的重算结果，让失败重试不至于重复授权。

新增授权晚一点出现主要影响可用性，撤权晚一点可能泄露数据。因此要求立即撤权时，应先同步更新权威拒绝边界或授权版本，使执行点拒绝陈旧结果，再异步清理共享表。仅加版本字段、继续无条件查旧行，没有保护作用。版本不匹配时，应拒绝或回到权威计算，不能静默放行。

重算还需要分批、限流、进度记录和失败恢复。共享数据是派生结果，应有按来源对账和从权威规则重建的工具。

## 6. 什么时候值得引入共享表

数据量取决于记录数、每条记录的主体数、来源数，以及是否展开组成员。一个大组未必产生很多共享行，但很多独立用户或规则共享同一批记录，仍可能导致膨胀。

上线前应使用代表性规模比较查询、重算、撤权和存储成本。简单内部系统用普通关联条件可能已经足够；可配置 SaaS 更需要统一共享语义，以及解释“权限从哪里来”的能力。

原草稿的资料线索：[Salesforce 多租户架构](https://architect.salesforce.com/fundamentals/platform-multitenant-architecture)、[历史架构演讲](https://www.slideshare.net/slideshow/understanding-the-salesforce-architecture-how-we-do-the-magic-we-do/53849712)、[数据库介绍](https://noltic.com/stories/what-is-salesforce-database)、[共享规则介绍](https://www.reco.ai/hub/sharing-rules-in-salesforce)、[架构基础](https://architect.salesforce.com/fundamentals/architecture-basics)。它们保留作延伸阅读；本文机制以上面的官方记录访问文档为依据，不以第三方限额或 Oracle 实现推测作为结论。

---

[系列总纲](ea-index.md) · 上一篇：[权限体系之 ABAC](ea-permission-abac.md) · 下一篇：[身份的抽象](ea-identity.md)
