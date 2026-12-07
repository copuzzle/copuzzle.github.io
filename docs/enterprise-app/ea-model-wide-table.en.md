---
date: 2023-11-22T14:36:36+08:00
slug: 'ea-bz-model-wide-table'
tags: ["EA"]
---

# The Wide Table Data Model | Can Wide Tables Be Flexible and Fast?

Past database practices have always advised us not to make tables too large, as doing so would lead to significant memory consumption when querying data; we have also used ETA to mitigate the issue of structural changes.  
However, Salesforce does not follow this practice—either it has the confidence to build a wide table and pack all attributes into it, or else this table is a custom business object for multiple customers. Below, let's take a look at how they achieve this.


Let me answer one question first: how wide does a wide table need to be to qualify as a wide table?  
According to the official documentation, its business entity can have 500 attributes. In other words, it is as wide as having 500 attributes. Of course, we don't know its specific implementation strategy, but I can speculate that it might shard by units of 100 attributes, consisting of 5 shards.

Let's set this question aside for now and return to the design philosophy of wide tables.


## Design of Data Structures

According to the official documentation, the following key tables are primarily used:

a. Object Metadata Table MT_Objects
-   It is also the metadata table for entities, used to store the definitions of all objects (including standard objects and custom objects).

-   Each custom object will have a record in this table, containing information such as the object name, API name, and description.

b. Field Metadata Table MT_Fields

-   The definition of custom fields is stored in another metadata table (e.g., internal fields or a similar structure).

-   Each field records its associated object, field name, API name, data type (such as text, number, date, etc.), length limit, and so on.

c. Data storage table MT_Data

-   The actual data is not stored in tables created separately for each custom object, but rather in a unified "wide table," commonly referred to as the sObject data table.

-   The design of this table is highly flexible, utilizing a structure similar to Key-Value Pair:
    -   ID column: Each record has a unique ID.
    -   Object type column: Identifies which object this record belongs to (via the object's prefix or internal identifier).
    -   Generic field column: Contains multiple generic columns (such as value1, value2, ..., valueN), which can store different types of data, with specifics interpreted by metadata.
    -   Large text/binary column: For long text, rich text, or file attachments, a separate storage mechanism is used (e.g., Blob storage).

This is the official documentation indicating the intent:
![alt text](media/multitenant-architecture-multitenant-data.png)

Values 0 ...ValueN elastic columns (also known as slots) store application data that is respectively mapped to the tables and fields declared in MT_Objects and MT_Fields. All Flex columns use a variable-length string data type so that they can store application data of any structured type (strings, numbers, dates, etc.). As shown in the figure below, two fields of the same object cannot be mapped to the same slot in MT_Data for storage; however, a single slot can manage information for multiple fields, provided that each field originates from a different object.

MT_Fields can use any of a variety of standard structured data types (such as text, numbers, dates, and date/time), or they can use special-purpose rich structured data types such as selection lists (enumerated fields), auto-numbering (auto-increment, system-generated serial numbers), formulas (read-only derived values), master-detail relationships (foreign keys), checkboxes (boolean values), email, URLs, and so on. MT_Fields can also be required (not null) and have custom validation rules (for example, one field must be greater than another); the platform enforces both of these rules.

When you declare or modify an object, the platform manages a row of metadata in MT_Objects that defines that object. Similarly, for each field, the platform manages a row in MT_Fields, including the metadata that maps the field to a specific flex column in MT_Data to store the corresponding field data. Because the platform manages object and field definitions as metadata rather than actual database structures, the system can tolerate online multi-tenant application architecture maintenance activities without preventing concurrent activities by other organizations and users. In contrast, online table redefinition in traditional relational database systems typically requires temporary locks and usually entails labor-intensive, complex processes and planned application downtime.

As shown in the simplified representation of MT_Data in the figure above, `弹性列是通用数据类型（可变长度字符串），这使平台能够在使用各种结构化数据类型（字符串、数字、日期等）的多个字段之间共享单个弹性列`.
This platform stores all Flex column data in a canonical format and uses `底层数据库系统数据类型转换函数（例如，TO_NUMBER、TO_DATE TO_CHAR）` as needed when applications read data from Flex columns or write data to Flex columns.

MT_Data also contains columns not shown in the diagram above. For example, there are four columns for managing audit data, including which user created a row and the creation time of that row, as well as which user last modified the row and the time when the row was last modified. MT_Data also contains an IsDeleted column, which the platform uses to indicate when a row was deleted.

We, Da Gen, can see this clearly now. So let's continue—like this: how do we ensure performance, and how do we retrieve data after flattening?

## Several Types of Indexes
Traditional database systems rely on native database indexes to quickly locate specific rows in a database table that contain fields matching specific conditions. However, creating native database indexes for the flex column of MT_Data is impractical, because the platform uses a single flex column to store data for many fields with different structured data types. Instead, the platform manages the MT_Data index by synchronously copying field data marked as indexed into the corresponding columns in the MT_Indexes data pivot table.
MT_Indexes contains strongly typed index columns, such as StringValue, NumValue, and DateValue, which the platform uses to locate field data of the corresponding data types. For example, the platform copies string values from the MT_Data Flex column into the StringValue field in MT_Indexes, copies date values into the DateValue field, and so on. The underlying index of MT_Indexes is a standard non-unique database index. When internal systems query search parameters that contain references to structured fields in objects, the platform's custom query optimizer uses MT_Indexes to help optimize associated data access operations.

They also implement an MT_Unique_Indexes for use as business constraints, and the unique constraints on objects may vary across different users.
To support the uniqueness of custom fields, the platform uses the MT_Unique_Indexes pivot table; this table is very similar to the MT_Indexes table, with the difference being that the underlying native database index of MT_Unique_Indexes enforces uniqueness. When an application attempts to insert duplicate values into a field requiring uniqueness, or when an administrator attempts to enforce uniqueness on an existing field containing duplicate values, the platform returns the corresponding error message to the application.


The overall implementation is as follows—do you understand?  
![alt text](media/multitenant-architecture-erd.png)
