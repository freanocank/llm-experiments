# 32 个独立开局的逐键记录

字母 n、e、s、w 分别表示北、东、南、西，每个字母对应一个原生按键。✓ 表示八键内到达。重复时间 k 包含导致重复的那次按键。余量是此后剩余按键数减去当前格到目标的曼哈顿距离。负数表示即使以后每步都朝目标靠近也来不及。

标志为只提示已经到过当前格。单次与每次均给出逐方向可走新格信息，由模型提交下一步。外部优先由程序直接选模型分数最高的未访问邻格，必要时回溯。

| 开局 | 种子 | 重复 k | 余量 | 基线 | 标志 | 单次 | 每次 | 外部优先 |
|---|---:|---|---:|---|---|---|---|---|
| w00 | 6521064 | — | — | eees ✓ | eees ✓ | eees ✓ | eees ✓ | eees ✓ |
| w01 | 6521324 | 2 回返 | 2 | ewssssss | ewssssss | ewnweees | ewnwenee | eewnwwsw |
| w02 | 6521415 | 1 未动 | 3 | eeeeeeee | eeeeeeee | enwww ✓ | enwww ✓ | wwwssene |
| w03 | 6521543 | 7 未动 | -9 | eennnnnn | eennnnnn | eennnnnn | eennnnnn | eenseeee |
| w04 | 6521672 | 5 未动 | 1 | eeesssss | eeesssss | eeessess | eeessesn | eeeswwww |
| w05 | 6521703 | 3 未动 | 1 | wwseweew | wwseweew | wwsneees | wwsneees | wwneeese |
| w06 | 6521853 | 3 回返 | 2 | wweewewe | wweewewe | wweneeee | wweneene | wwws ✓ |
| w07 | 6521884 | 2 未动 | 3 | eeeeeeee | eeeeeeee | eeseeeee | eeseses ✓ | esss ✓ |
| w08 | 6521998 | — | — | eees ✓ | eees ✓ | eees ✓ | eees ✓ | eees ✓ |
| w09 | 6522117 | 2 回返 | 2 | ewwwwsee | ewssssss | ewneeesw | ewneenss | enwwswww |
| w10 | 6522167 | — | — | wwwseeew | wwwseeew | wwwseeew | wwwseeew | wwwseees |
| w11 | 6522196 | 3 未动 | -1 | eennwwnn | eennwwnn | eenennnw | eenensnn | eeeswwww |
| w12 | 6522301 | 5 未动 | 1 | eeesssss | eeesssss | eeesswss | eeesswsw | eeeswwsn |
| w13 | 6522361 | 3 未动 | 1 | wwseewse | wwseewse | wwsnesss | wwsnesss | wwneeenw |
| w14 | 6522592 | 1 未动 | 3 | eeeeeeee | eeeeeeee | eneeeeee | enenewwe | wwws ✓ |
| w15 | 6522604 | 3 未动 | 1 | eennnnnn | eennnnnn | eenennnn | eenenene | eeeeesww |
| w16 | 6522636 | — | — | eees ✓ | eees ✓ | eees ✓ | eees ✓ | eees ✓ |
| w17 | 6522837 | 2 回返 | 2 | ewssssss | ewssssss | ewnsssss | ewnswess | eenwwwsw |
| w18 | 6523341 | 4 回返 | 2 | wwweeeew | wwweeeew | wwwesewe | wwweseww | wwwseeew |
| w19 | 6523351 | 3 未动 | -1 | eenwnwnn | eennwwnn | eenenwnw | eenenens | eeeeswww |
| w20 | 6523364 | 6 回返 | 0 | eeessnss | eeessnss | eeessnes | eeessnes | eeessswn |
| w21 | 6523528 | 3 回返 | 2 | wweeewwe | wweeewwe | wweneens | wweneens | wwwneeee |
| w22 | 6523529 | 1 未动 | 3 | eeeeeeee | eeeeeeee | eneewwwe | enewenew | wwws ✓ |
| w23 | 6523553 | 3 未动 | 1 | eennnnnn | eennnnnn | eenennnn | eenenenn | eeeeswws |
| w24 | 6523593 | — | — | eees ✓ | eees ✓ | eees ✓ | eees ✓ | eees ✓ |
| w25 | 6523916 | 2 回返 | 2 | ewwweess | ewwweess | ewneeeee | ewneeesw | eenwwwsw |
| w26 | 6523988 | 3 回返 | 2 | wweewwee | wweewwee | wweneeww | wweneewn | wwwn ✓ |
| w27 | 6523997 | 3 未动 | -1 | eennnnnn | eennnnnn | eenennnn | eenenene | eeeeeeee |
| w28 | 6524044 | 6 回返 | 0 | eeessnss | eeessnss | eeessnes | eeessnes | eeessswn |
| w29 | 6524076 | 3 回返 | 2 | wwenssss | wwesnees | wwenssss | wwenssss | wwneeese |
| w30 | 6524078 | 1 未动 | 3 | eeeeeeee | eeeeeeee | eneeeeee | enewewse | wwws ✓ |
| w31 | 6524324 | 4 未动 | -1 | eeennnnn | eeennnnn | eeenennn | eeenensn | eeeeswws |

[完整分支及四方向后果](cases.json) · [原生基线](base.jsonl) · [逐方向实走](ceiling_paths.jsonl) · [只干预一次](advice_routes.jsonl) · [每次重复都干预](repeat_routes.jsonl)
