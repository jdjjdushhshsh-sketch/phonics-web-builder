# 自然拼读分组规则与拼读拆解

## 分组原则

按**发音规律**而非字母顺序分组。目标是孩子学完一家，就能把规律迁移到同家新词上。

常用家族（按此顺序排列，可按需增删）：

| 家族 key | 规律 | 典型词 |
|---|---|---|
| short a | a 在闭音节读 /æ/ | bad, cat, rabbit |
| short e | e / ea 在闭音节读 /e/ | bell, bread, heavy |
| short i | i 在闭音节读 /ɪ/ | pig, pill, drink |
| short o | o 在闭音节读 /ɒ/ | dog, box, top |
| short u | u / ou 读 /ʌ/ | cup, nut, enough |
| long e | ee / ea / ey 读 /iː/ | see, seat, key |
| magic e | a_e / ai / ay 读 /eɪ/ | cake, rain, play |
| long i | i_e / igh / ie / uy 读 /aɪ/ | bike, bright, pie, buy |
| long o | oa / ow / o_e 读 /əʊ/ | boat, snow, those |
| oo / ou | 长音 /uː/ | moon, food, soup, group |
| r-controlled | ar / or 读 /ɑː/ /ɔː/ | car, for, record |
| er / ir / ur | 读 /ɜː/ 或词尾 /ə/ | her, letter, September |
| consonant digraph | ch / sh / th / oi 读一个音 | chips, shop, oil |
| long u | u 读 /juː/ 或 /uː/ | cute, useful, music |
| phrases | 短语连读，不作单音规律 | take off, turn into |

**注意**：
- 一个词只进一个家族。若一词同时符合多家规律，选最贴合其拼写高亮的那一组。
- 若某个规律下只有 1~2 个词，可并入最接近的家族，不要为凑数造空家。
- 短语单独成家，避免孩子拿短语去找不存在的"拼读规律"。
- 规则说明用**中文口诀**（老师讲给孩子听），单词释义和例句用**英文**。

## 拼读拆解 `p` 字段

格式：`块1|块2|块3`，用 `|` 分隔；在需要高亮的块前加 `*`。

示例：

| 词 | p | 说明 |
|---|---|---|
| bad | `b|*a|d` | 高亮短音 a |
| rabbit | `r|*a|bb|it` | 高亮 a，双写 b 单独成块 |
| bright | `br|*igh|t` | 高亮 igh，gh 不发音 |
| chocolate | `*ch|o|co|late` | 高亮 ch |
| that's enough | `that's|*enough` | 短语按词切块，块可含撇号 |
| food group | `*foo|d gr|*oo|p` | 多块高亮也支持 |

### 硬约束

1. 去掉 `*` 后按顺序拼接所有块，必须等于单词 `w`（大小写、空格、标点都要对上）。
2. **不要出现完全相同的两块**——例如 `b|*u|b|b|i|sh` 里有两个 `b`。拼图用 `disabled` 防止重复点击，两个外观相同的块会让孩子以为"点不上"。若必须拆分重复字母，改成不等长的块，如 `b|*u|bb|i|sh`。
3. 块数不宜过多，控制在 6 块以内（含 6）。超过 6 块孩子不易完成。
4. 高亮块要真实反映本家族规律，不要把规律不匹配的词硬塞进某家。

## 常见易错点（来自实战）

- `real` 的 `ea` 读 /ɪə/，不是长音 /iː/，应进 r-controlled 而非 long e。
- `sometimes` / `wonderful` 里的 `o` 读 /ʌ/，高亮的是 o 但规律是 short u——要么移到 short u 家，要么进短语/整体认读家。
- `ow` 有 /əʊ/（snow）和 /aʊ/（cow）两种，别混在一家。
- `ea` 有 /iː/（seat）、/e/（bread）、/ɪə/（near）三种，必须分开归家。
