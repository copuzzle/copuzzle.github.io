---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-permission-abac'
tags: ["EA"]
---

# 权限体系之 ABAC｜把访问判断变成可解释的策略

企业应用的权限经常从几个角色开始：管理员、项目经理、普通成员。接下来客户要求，经理只能管理自己负责的项目，外部成员只能修改自己创建的任务，项目归档后不能继续编辑。

这些要求不只取决于角色，还取决于资源归属和当前状态。继续新增角色，会让角色越来越多，仍然难以表达真正的条件。

ABAC，即基于属性的访问控制，把主体、资源、动作，以及必要的环境属性作为策略输入。这是 [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) 描述的基本思路。下面讨论如何落实到项目管理 SaaS；示例策略和组合语义是本文的设计选择。

## 1. 一次访问包含几个不同问题

“能修改任务”可能拆成四层：是否可以使用编辑功能，是否有任务对象编辑权限，是否可以编辑这条任务，以及是否可以修改预算字段。

只控制按钮解决不了 API 访问；记录可见也不代表所有字段可见。实现可以分层，但调用方最好使用统一入口，避免每个接口自行拼装权限。

主体使用当前租户内的成员身份。先把 `member_id` 理解为“某账号在某租户中的成员标识”，完整模型见[身份的抽象](ea-identity.md)。只有全局账号而没有组织上下文，容易把一个租户的能力带到另一个租户。

## 2. 把业务要求写成策略

以“项目成员只能修改本项目未归档任务”为例，下面是受限策略结构的伪 DSL，不对应某个引擎的现成语法：

```yaml
id: project-member-edit-task
version: 3
target:
  resource_type: task
  action: update
effect: allow
condition:
  all:
    - subject.membership_status == active
    - subject.tenant_id == resource.tenant_id
    - is_project_member(subject.member_id, resource.project_id)
    - resource.archived == false
    - resource.project_archived == false
```

角色可以成为 `subject.roles` 中的属性，关系也可以成为输入。增加的是表达条件的能力，以及集中管理条件的边界。

多个策略一起生效时，还需要组合规则。本文采用：系统强制约束全部满足、存在匹配的允许策略、没有匹配的拒绝策略，才允许访问；无法求值按拒绝处理。这不是 ABAC 唯一的选择，但规则作者和执行代码必须使用同一语义。

租户隔离、成员停用和对象级能力可以放入系统强制约束，普通租户策略不能覆盖。属性来自受信任的服务端数据，客户端传入的 `is_admin=true` 不能成为授权依据。

[![ABAC 执行链：属性与策略参与决策，执行层分别完成单条检查和列表范围过滤](media/ea-abac.svg)](media/ea-abac.svg)

## 3. 决策与执行的职责

策略管理负责版本和发布，属性层读取成员和资源状态，决策层求值，执行点落实到查询、修改和导出。第一版完全可以在单体应用中实现，不需要为每个职责部署独立服务。

可以先稳定两个逻辑接口：

```text
authorize(context, action, resource, changed_fields)
  -> allow / deny + reason_code + policy_version

compile_scope(context, action, object_type)
  -> query_predicate + readable_fields + policy_version
```

前者处理明确的一条资源，后者处理“哪些资源可以访问”。两者不能各自维护一套规则，否则会出现列表看不到、详情却能打开的差异。

修改时还要检查变更字段。能编辑标题，不代表能把任务迁移到任何项目。对归属字段，要检查原资源和目标关系，并明确哪些条件看变更前值、哪些看候选新值。

## 4. 把策略变成查询才是难点

如果先查二十条任务，再逐条判断权限，页面可能只剩三条。总数、聚合结果也可能已经暴露无权访问的数据。对于可下推的策略，应先形成授权范围，再排序和分页。

```sql
SELECT t.id, t.title
FROM task t
WHERE t.tenant_id = :verified_tenant_id
  AND t.archived = false
  AND EXISTS (
    SELECT 1 FROM project_member pm
    JOIN project p
      ON p.tenant_id = pm.tenant_id AND p.id = pm.project_id
    WHERE pm.tenant_id = t.tenant_id
      AND pm.project_id = t.project_id
      AND pm.member_id = :verified_member_id
      AND pm.status = 'active'
      AND p.archived = false
  )
ORDER BY t.id
LIMIT :page_size;
```

这个片段只展示示例策略的资源条件。对象权限、成员有效性、拒绝策略和字段选择仍需统一执行，不能直接以这个 SQL 代替完整授权。表名和字段名来自受控元数据，值通过参数绑定。

不是所有条件都能编译成 SQL。实时调用外部服务的判断，很难用于百万条记录的集合过滤。策略能力可以分为可直接下推、可通过预计算查询、仅支持单条决策三类。不支持集合查询的条件，应限制适用入口或设计受控扫描流程，不能静默忽略。

[Sharing Rules](ea-data-access.md) 是把部分记录访问关系预先转化为可查询数据的思路。它会带来维护和撤权时效问题，并不会自动消除复杂度。

## 5. 变化之后，授权也必须变化

用户读到任务后，项目可能归档。写入前重新查一次仍有检查与写入之间的窗口。强一致要求下，要把相关检查与写操作放进受保护的事务，或通过版本条件更新，并让状态变更路径参与同一并发协议。

权限缓存可能需要策略版本、成员授权版本和资源版本。短 TTL 只能限制陈旧时间，不能代表立即撤权。对离职、封禁，可以先同步停用成员或提升授权版本，再清理派生数据。执行点必须实际检查版本，版本号才有意义。

长时间导出应在开始和交付结果时校验权限。是否在执行中持续检查，要按业务要求明确；提交时的一次授权不能成为永久许可。

## 6. 策略应当能解释，也能回归

管理员需要回答“为什么这个人看不到这条任务”。可以保留原因码、命中策略版本和授权来源，再通过受控诊断界面展示。普通用户的拒绝消息不应泄露敏感对象属性。

策略发布前，用代表性主体和资源模拟新增授权、失去授权和求值失败。回归至少覆盖跨租户、成员停用、项目归档、字段级拒绝，以及单条、列表、计数和导出的一致性。

还应保留业务校验边界。“能否修改任务”属于授权，“工期不能为负”属于数据约束。把所有规则塞进权限引擎，会混淆错误含义，也会让查询编译越来越困难。

---

[系列总纲](ea-index.md) · 上一篇：[业务的关系](ea-model-relations.md) · 下一篇：[Sharing Rules](ea-data-access.md)
