---
date: 2023-11-22T14:36:36+08:00
slug: 'ea-bz-model-eav'
tags: ["EA"]
---

# The EAV Data Model | Flexible, Fast Storage for Business Attributes

## 1. What is EAV
The EAV (Entity-Attribute-Value) model is a flexible database design pattern that enables the storage and management of custom attributes by splitting data into entity tables, attribute tables, and value tables. Its core idea is to transform fixed attributes in "columns" of traditional tables into dynamic records in "rows", thereby supporting infinitely extensible heterogeneous data.

I believe the most successful application of this pattern is none other than WordPress, whose metadata system (such as the wp_postmeta table) is a quintessential example of the EAV model. For instance, the metadata (such as author, tags, and custom fields) for a blog post (entity) is dynamically stored via meta_key (attribute) and meta_value (value), enabling plugin extensions without modifying the core table structure.

For an entity, such as a customer table customer, we typically represent it as follows:

| id    | name | birthday | ... |
| ----- |------ |------ | ----- | 
| 1 | John | 2002-09-23 |
| 2 | Alan | 1993-02-03 |

On the EAV side, however, it is divided into metadata and values for separate storage:
**entity_meta**

| id    | name | fields | 
| ----- |------ |------ |
| 1 | customer | [{"key":"name", "type":"string", "key":"birthday", "type":"date"}] |


** field_value**

|id|entity_id| field_key|meta_value|
| -------- |------ |------ | ------ | 
|1|	1|name|John|
|2|	1|birthday|2002-09-23|
|3|	2|name|	Alan|
|5	|2|birthday|1993-02-03|


## 2. Characteristics and General Practices of the EAV Model

As can be seen from the table above, its adaptability is very strong. For example, if you need to add an age field to this table, you do not need to modify the table structure; you only need to modify the table records. Therefore, it possesses strong `动态扩展性`​.

If our users have diverse needs, some companies may need an age field for their customers, while others only need a job title and do not need age. To design a table that works for everyone, the traditional approach includes fields for both age and gender, which introduces sparse data. In a relational database, much of that space can be wasted. From this perspective alone, EAV offers `比较好的存储效率`. Of course, to support flexible storage, meta_value is usually defined as a variable-length varchar field so it can accommodate longer values. We will return to this point later.

As mentioned above, in the early stages of a project, since requirements may also be evolving rapidly and the data volume is relatively small, using this can make business development more agile.

We can easily conceive that his shortcomings are also obvious, even to the point of being unacceptable.  
When we need to query a single customer, it is still acceptable, `select * from field_value where entity_id=2;`

When you need to query something that is a list, it becomes rather cumbersome: how do you filter out all entries of the customer type? The field_value `entity_type` attribute? It seems possible, but even WordPress, which is highly flexible despite its relatively small data volume, wouldn't implement this approach.

A common practice is to store core fixed fields (such as article titles) in traditional tables, with custom attributes extended via EAV. For example, WordPress's wp_posts table stores the basic information for various types of custom content (content-type), such as articles, while wp_postmeta handles only extended fields.
Thus, the design becomes:

**entity_value**

| id    | name | parent_id | entity_type | create_by| update_by| create_at | last_update|
| ----- |------ |------ |---- |---- |---- | --- | --- |
| 1 | John| 0 | customer | xx | xx | xx | xx | 
| 2 | Alan | 0 | customer | xx | xx | xx | xx | 

Other relatively dynamic attributes are still placed in field_value; this structure is sufficient for scenarios involving tens of thousands of business entities.

Applicable Phases:
​Early Business Stage: Requirements are not yet stable, requiring rapid trial and error.
​Custom Attribute Scenario: Attributes change frequently or are highly heterogeneous

If an entity has a relatively large amount of data, the entity table can be separated, and dynamic attribute values can also be considered for separation accordingly, resulting in customer and customer_field_value. This approach allows the core business logic of the entity to be placed within the core table. This practice sacrifices some flexibility but balances performance. From a business perspective, it can also be said that this business has matured or was critical from the outset, thus requiring isolation. With this, I have completed application scenarios at the 10k–10M scale.

For most technical articles, this is probably where they end. Also, can dynamic attributes not participate in filtering? Do we really need to add an attribute, and if it's to be filterable, do we have to modify the entity table structure? To make an attribute filterable, do we have to migrate data?
Our goal is to build medium- to large-scale enterprise applications, so let's continue.

## 3. Advanced: Enterprise-Level Practices for Jira
First, consider a few questions:

1. How does the entity_value table perform complex queries in combination with the entity table and other tables?
2. How do you write filter conditions and implement type conversion via encoding when converting all data types to varchar format?
3. How is performance ensured, whether filtering occurs in memory or in the database?

Of course, if the domain abstraction can be anchored to the attributes of the entity table, the above questions may not need to be addressed, or if the data volume is relatively small, loading field_value into memory for transformation and computation might just be tolerable.

Discussing this issue is relatively difficult, as it may be related to the business type, technical investment, and the layering and abstraction of software; we will break it down into multiple phases to address it.

#### Solving Type Issues
A single character and a string of characters cannot be compared for size, nor does it make sense.
Therefore, in storage, we can sacrifice some space in exchange for the possibility of performing computational operations.
The improvement approach is to divide the field_value values into several types for storage.
** field_value**

|id|entity_id| field_key| string_value| number_value | text_value | date_value |
| -------- |------ |------ | ----- | --- | --- | --- |
|1|	1|title| PM | |
|2|	1|birthday| | ||2002-09-23|
|3|	2|title| UI Designer |
|5	|2|birthday| | ||1993-02-03| 
|5	|2| age | | 23 ||| 

Let's first analyze the structure of this expression: string is a varchar variable-length type used to store short text; number is a float that can accommodate several numeric types simultaneously, resulting in some space waste; text is similar to varchar and stores large text in external storage; date could actually be implemented using number, but since dates are a popular data type in systems, separating them out makes practical sense.

Correspondingly, we need to improve the storage of fields. Since the behavior for reading different attribute values has become differentiated, we need to add a type field to it to distinguish between data reading and data transformation behaviors.
Considering the convenience of managing attributes as well as the independence of the entity table, both factors compel us to store fields independently: attributes are treated as metadata, and since the amount of data is relatively small, all custom attribute fields for entities are stored together.

**custom_field**

|id|entity_type| key| label| field_type | 
| -------- |------ |------ | ----- | --- | 
|1|	customer | title| Job title | | string
|2|	customer |birthday| Birthday | date |
|5| customer | age | Age | int |

Having reached this point, let's review the issue just now: points 1, 2, and 3 have been addressed to some extent, but it seems they haven't been fully resolved; writing SQL also appears to be quite difficult.  
In fact, using such a scheme is no longer suitable for querying data via manual SQL. The correct practice is to pass down the upper-level conditions; the DAO layer needs to combine the metadata of custom_field, perform a level of data type checking, and then generate the corresponding SQL.

The implementation of the above approach can currently be regarded as a successful case with Jira. In fact, much can be learned from the design of Jira's table structure, and we will later also discuss other business designs in relation to it.

> [!NOTE] Engineering
> Generally speaking, for an enterprise application, once we have defined the entities, the DAO data access layer and the code data structures for those entities should be generated by tools. If this is not the case, it may indicate that abstraction should be implemented in this area; or even if there are few entities and tooling is not yet in place, the code behavior at the model layer should still be consistent.

## Conclusion
The EAV model is like a double-edged sword: it offers infinite possibilities for dynamic business, but also brings challenges related to performance and complexity. We explored how to leverage its characteristics within a relational database in specific project practices, illustrating with examples how flexibility and performance can be balanced. Of course, this topic can be further expanded to implement a generalized entity-attribute-value DAO layer, with basic operations including query, update, and delete. We will have the opportunity to continue this discussion later.

ref: 
[Wordpress and the Curse of EAV](https://www.antradar.com/blog-wordpress-and-the-curse-of-eav)
[Modelling dynamic attributes - Blueprints for the Entity-attribute-value model](https://database-modelling.com/article/modelling-dynamic-attributes-blueprints-for-the-entity-attribute-value-model-eav)
