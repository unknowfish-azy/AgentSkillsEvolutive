---
name: chinese-fulltext-zero-results
description: 中文全文检索「整句查不到、拆开词就能查到」的定位与修复。当 MySQL FULLTEXT / SQLite FTS5 检索出现中文整句零结果、或评测里「用户原样整句」口径远低于「人工空格分词」口径时使用。核心结论是索引端与查询端分词粒度不匹配，通常不需要引入 jieba/IK 等分词器。
agent_created: true
version: 0.1.0
status: beta
---

# 中文全文检索零结果：索引端 vs 查询端分词不匹配

## 适用症状

- 中文整句（如「骑电驴送外卖头盔卡扣松着算不算白戴」）检索 **total=0**；
- 同样的话手工用空格拆成关键词（「骑电驴 头盔 卡扣」）就能查到；
- 评测报告里 raw 口径（用户原样整句）Recall 极低（如 0.083），
  tokens 口径（人工分词）却很高（如 0.979）。

**看到「没有中文分词器」这类结论时，先别急着装分词库。**

## 第一步：确认索引端到底是什么粒度

大多数情况下索引端其实**已经**做了切分，坏的只有查询端：

```sql
-- MySQL：看建表语句里的 parser
SHOW CREATE TABLE your_table;
-- 关注 fulltext index ... with parser ngram   ← ngram_token_size 默认 2（bigram）

-- SQLite FTS5：看 tokenize
SELECT sql FROM sqlite_master WHERE name LIKE '%fts%';
-- 关注 tokenize='unicode61' / 自定义 bigram 写入
```

若索引端是 `ngram`（2-gram），索引里存的是「骑电」「电驴」「送外」……此时把整句
原样传给 `MATCH ... AGAINST`，MySQL 会把它当成**一个完整词条**去比对 —— 永远匹配不上。

## 第二步：用「三口径对比」证实，别猜

同一批查询，分别发送三种形式，对比 total 与正确结果 rank：

1. `raw`：用户原样整句
2. `tokens`：人工空格分词
3. `bigram`：按索引粒度切分后的串

判定规则：

| 现象 | 结论 |
|---|---|
| raw=0，bigram 有结果且 rank 与 tokens 持平 | **纯查询端未切分**，切了就好 |
| raw=0，bigram=0，tokens 有结果 | 索引端 parser 没生效，需重建索引 |
| 三者都差 | 不是分词问题，是同义词/语义问题，转向量或同义改写 |

## 第三步：修复 —— 查询端切成与索引端同构

不要动索引、不要引入第三方分词器。写一个切分函数，逻辑与索引端对齐：

- 连续中文段：长度 1 保留单字，长度 ≥2 按步长 1 滑窗切 2-gram；
- 连续英数段：整段作为一个词条并转小写（`HIV` → `hiv`）；
- 标点、空白及其它符号：一律当分隔符丢弃。

> 附带好处：丢掉标点也避开了 MySQL BOOLEAN MODE 里
> `+ - > < ( ) ~ * "` 这些运算符被用户输入误触发的问题。

Java 版（可直接复制）：

```java
public static String toMatchQuery(String q) {
    if (q == null) return "";
    String s = q.trim();
    if (s.isEmpty()) return "";
    StringBuilder sb = new StringBuilder();
    int i = 0, n = s.length();
    while (i < n) {
        char c = s.charAt(i);
        if (isCjk(c)) {
            int j = i; while (j < n && isCjk(s.charAt(j))) j++;
            appendCjk(sb, s.substring(i, j)); i = j;
        } else if (isAlnum(c)) {
            int j = i; while (j < n && isAlnum(s.charAt(j))) j++;
            append(sb, s.substring(i, j).toLowerCase(Locale.ROOT)); i = j;
        } else { i++; }   // 标点/空白 → 分隔符
    }
    return sb.toString().trim();
}
// appendCjk: len==1 保留；否则 for (k=0;k+1<len;k++) append(substring(k,k+2))
// isCjk: c >= '\u4e00' && c <= '\u9fff'
```

Python 版（与 SQLite FTS5 写入端共用一份逻辑，务必保持同步）：

```python
def bigram(text):
    toks = []
    for seg in re.findall(r"[\u4e00-\u9fff]+", text.lower()):
        if len(seg) == 1:
            toks.append(seg)
        else:
            toks.extend(seg[i:i+2] for i in range(len(seg) - 1))
    toks.extend(re.findall(r"[a-z0-9]+", text.lower()))
    return " ".join(toks)
```

**改在 Service 层（传参前），不要改在 Mapper 的 SQL 里**：PageHelper 之类的
分页插件会自动生成 count 查询，只有 Service 层统一处理才能保证列表与总数一致。

## 预期效果（实测参照）

某项目 48 条人工语义用例，修复后：

| 口径 | Recall@5 | Top1 | MRR@10 |
|---|---|---|---|
| tokens | 0.979 → 0.979（零损伤） | 0.771 → 0.771 | 0.867 → 0.867 |
| raw | **0.083 → 0.938** | 0.042 → 0.563 | 0.057 → 0.737 |

BOOLEAN MODE 下多词条默认 OR，召回量会显著变大（整句从 0 条涨到几百条），
但相关度排序仍把正确结果顶在前面 —— **不要**因此改用 `+` 前缀收紧，会掉召回。

## 验证清单

1. 双口径评测各跑一遍：raw 必须大幅上升，**tokens 必须不变**（变了说明损害了既有能力）；
2. 跑既有回归测试集确认没打坏别的通道；
3. 直接打接口传原句，确认 total > 0 且 top1 正确（不要只信评测汇总数字）。

## 剩下的别误判

修复后仍失败的用例，若 **tokens 口径同样差**，那不是分词问题，是同义词/语义问题
（如「半夜情绪崩溃…有什么热线」）。这类该上向量通道或同义改写词典，
继续调分词器没有意义 —— 先按第二步的判定表分类，再决定投入方向。

## 常见坑

- **多套检索通道各写各的分词**：SQLite 侧切了 bigram、MySQL 侧没切，
  于是「RAG 通道正常、主搜索通道全挂」。改完务必让两端逻辑对齐并在注释里互相指名。
- **Jar 被锁导致改了没生效**：`mvn package` 报
  `Unable to rename xxx.jar to xxx.jar.original` 就是旧进程还持有 jar。
  先 kill 持有进程再打包，并用文件独占打开复核锁已释放（注意别杀 IDE 的语言服务进程）。
- **改了没重评**：评测报告是上一次跑的结果，重跑前先备份，用生成时间确认跑的是新结果。
