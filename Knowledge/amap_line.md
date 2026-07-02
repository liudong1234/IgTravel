# 高德地图路线规划 API 学习文档

## 1. API分类

路线规划主要包含以下几类：

| 类型               | 说明            | 使用场景       |
| ------------------ | --------------- | -------------- |
| 驾车路线           | Driving         | 自驾、出租车   |
| 步行路线           | Walking         | 徒步导航       |
| 骑行路线           | Bicycling       | 自行车、电动车 |
| 公交路线           | Transit         | 地铁+公交      |
| 距离矩阵           | Distance Matrix | 多点距离计算   |
| 路径规划（多策略） | Route Planning  | 综合规划       |

------

# 2. 基本请求格式

所有 Web API：

```
https://restapi.amap.com/v5/direction/{type}
```

例如

```
https://restapi.amap.com/v5/direction/driving
```

所有请求均需要：

```
key=你的Key
```

------

# 3. 驾车路线

接口：

```
GET
/v5/direction/driving
```

## 必填参数

| 参数        | 说明       |
| ----------- | ---------- |
| key         | API Key    |
| origin      | 起点经纬度 |
| destination | 终点经纬度 |

格式：

```
origin=116.481028,39.989643

destination=116.465302,40.004717
```

------

## 常用参数

| 参数          | 说明         |
| ------------- | ------------ |
| strategy      | 路线策略     |
| waypoints     | 途经点       |
| avoidroad     | 避开道路     |
| avoidpolygons | 避开区域     |
| ferry         | 是否允许轮渡 |
| show_fields   | 返回扩展信息 |

------

### strategy

常用：

```
0 速度优先

1 费用优先

2 距离最短

3 不走高速

32 综合推荐（推荐）
```

------

### waypoints

多个点：

```
116.3,39.9;116.4,39.8;116.5,39.7
```

最多支持多个途经点（具体数量受接口限制）。

------

### avoidroad

```
avoidroad=长安街
```

可避开指定道路。

------

### avoidpolygons

避开一个区域

```
lng1,lat1,lng2,lat2,...
```

例如：

```
116.3,39.9,116.4,39.9,116.4,40.0,116.3,40.0
```

------

# 4. 驾车返回结果

主要结构：

```
{
  "route": {
    "paths": [
      {
        "distance": "15230",
        "duration": "1200",
        "cost": {
          "tolls": "15"
        },
        "steps": [
          {
            "instruction": "直行",
            "road_name": "建国路",
            "distance": "500",
            "polyline": "..."
          }
        ]
      }
    ]
  }
}
```

重点字段：

| 字段           | 含义         |
| -------------- | ------------ |
| distance       | 总距离（米） |
| duration       | 总耗时（秒） |
| tolls          | 高速费用     |
| traffic_lights | 红绿灯数量   |
| restriction    | 是否限行     |
| steps          | 导航步骤     |
| polyline       | 路径坐标     |

------

# 5. 步行路线

接口

```
/v5/direction/walking
```

参数

```
origin

destination

key
```

返回

```
distance

duration

steps

polyline
```

相比驾车更简单。

------

# 6. 骑行路线

接口

```
/v5/direction/bicycling
```

参数基本一致。

返回

```
distance

duration

steps

polyline
```

支持自行车专用道路。

------

# 7. 公交路线

接口

```
/v5/direction/transit/integrated
```

必填：

```
origin

destination

city

key
```

例如：

```
city=北京
```

返回：

```
transits
```

每条公交方案：

```
公交

地铁

步行

换乘

总时间

总费用
```

------

# 8. 距离矩阵

接口：

```
/v5/direction/distance
```

用途：

批量计算距离。

参数：

```
origins=116.3,39.9|116.4,39.8

destination=116.5,39.7
```

返回：

```
距离

时间
```

适合：

- 配送
- 调度
- 最近司机
- 最近门店

------

# 9. polyline路径

所有路线都会返回

```
polyline
```

例如

```
116.1,39.9;116.2,39.8;116.3,39.7
```

解析：

```
经度,纬度;
经度,纬度;
...
```

直接画折线即可。

------

# 10. steps（导航步骤）

每一步：

```
{
    "instruction":"右转",
    "road_name":"人民路",
    "distance":"320",
    "duration":"40",
    "polyline":"..."
}
```

字段：

| 字段        | 含义     |
| ----------- | -------- |
| instruction | 导航文字 |
| road_name   | 道路名   |
| distance    | 本段距离 |
| duration    | 本段时间 |
| polyline    | 本段轨迹 |

------

# 11. 常见策略

驾车策略：

```
速度最快

距离最短

少收费

不走高速

躲避拥堵

综合推荐
```

不同策略会返回不同路线。

------

# 12. 返回状态

```
{
    "status":"1",
    "info":"OK"
}
```

判断：

```
status == 1

表示成功
```

失败：

```
status == 0
```

查看

```
info
```

即可。

------

# 13. 请求示例

```
GET

https://restapi.amap.com/v5/direction/driving?
key=你的Key
&origin=116.481028,39.989643
&destination=116.465302,40.004717
&strategy=32
```

------

# 14. 响应示例（简化）

```
{
  "status": "1",
  "route": {
    "paths": [
      {
        "distance": "5280",
        "duration": "620",
        "cost": {
          "tolls": "0"
        },
        "steps": [
          {
            "instruction": "沿建国路直行",
            "distance": "500",
            "polyline": "116.48,39.99;116.47,39.99"
          }
        ]
      }
    ]
  }
}
```

------

# 15. 常见错误

| 错误                   | 原因             |
| ---------------------- | ---------------- |
| INVALID_USER_KEY       | Key 错误         |
| DAILY_QUERY_OVER_LIMIT | 超过每日配额     |
| INVALID_PARAMS         | 参数错误         |
| SERVICE_NOT_AVAILABLE  | 服务不可用       |
| USERKEY_PLAT_NOMATCH   | Key 与平台不匹配 |

------

# 16. 开发流程

```
获取 Key
    │
    ▼
获取起点/终点坐标
    │
    ▼
调用路线规划 API
    │
    ▼
解析 JSON
    │
    ├── 总距离
    ├── 总耗时
    ├── 导航步骤
    ├── polyline
    └── 费用信息
    │
    ▼
地图绘制路线
```