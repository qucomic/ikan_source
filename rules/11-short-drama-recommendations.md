# 短剧推荐规则

短剧推荐适用于移动端视频规则。设置 `contentType: "video"`，并保留 `enableDiscover: true`（默认值）。如果来源只提供短剧推荐，可以省略 `discoverUrl` 并关闭 `enableSearch`。

## 入口与解析

- `recommendUrl` 是首批推荐请求。支持普通 URL、分页模板、请求对象和 `@js:` 地址规则。对象可以指定 `method`、`headers` 和 `body`。
- 只配置 `recommendUrl` 时，继续使用 `discover*` 提取作品、用 `discoverNextUrl` 加载下一批，并用 `chapter*`、`content*` 取得目录与播放源。未配置 `recommendUrl` 时使用默认分类入口。
- 同时配置 `recommendFeed` 时，短剧推荐使用独立映射。普通分类继续解析各自的发现规则。

| `recommendFeed` 字段 | 作用 |
| --- | --- |
| `list` | 必填，相对整个推荐响应提取作品列表。 |
| `title` | 必填，相对当前作品提取标题。接口字段名由选择器决定。 |
| `id` | 稳定作品标识。缺省时使用规范化后的作品 `url`。两者至少配置一个。 |
| `url` | 作品详情页或目录 API。与 `chapter*` 配合可按需取得全集。 |
| `poster` | 可选封面，支持地址、地址数组或图片资源对象。 |
| `media` | 可直接播放的短视频或预览。多个值表示同一条视频的候选 [视频资源](01-fields.md#视频资源与清晰度)。 |
| `episodes` | 可选完整剧集目录，内含 `list`、`title`、`id`、`url`、`media` 映射。 |
| `mediaRole` | 外层 `media` 已是完整单条视频时可设为 `full`。即使提供详情地址与目录规则，也直接播放外层资源。 |
| `nextRequest` | 可选续批规则，接收当前响应，生成下一次请求。 |

三种地址分别对应不同阶段。作品 `url` 供 `chapter*` 获取目录，单集 `url` 供 `content*` 获取播放信息，`media` 供播放器直接打开。相对地址以当前响应对应的请求地址为基准。

## 单条视频与游标

下面是完整的示例规则。接口地址和选择器需要按实际来源替换。

```json
{
  "id": "example-short-clips",
  "name": "短视频推荐示例",
  "host": "https://example.com",
  "contentType": "video",
  "enableSearch": false,
  "recommendUrl": {
    "url": "/api/shorts/feed",
    "method": "GET",
    "headers": {"Accept": "application/json"}
  },
  "recommendFeed": {
    "list": "@json:$.items[*]",
    "id": "@json:$.id",
    "title": "@json:$.title",
    "poster": "@json:$.poster",
    "media": "@json:$.media",
    "nextRequest": "@js:(() => { const data = JSON.parse(result); return data.cursor ? {url: '/api/shorts/feed?cursor=' + encodeURIComponent(data.cursor), method: 'GET'} : null; })()"
  }
}
```

只有稳定 ID 和播放地址的短视频可以省略 `url`。完整视频还有详情页时，可以加上 `url` 映射并设置 `"mediaRole": "full"`，页面继续只播放完整视频。

## 接口内嵌全集

`episodes.list` 相对当前作品提取完整剧集列表。其他 `episodes` 字段相对单集提取。每集至少有 `media` 或单集 `url`。有 `media` 时直接播放。只有单集 `url` 时，配置顶层 `contentItems`，需要转换请求时再配置 `contentUrl`。建议映射稳定单集 `id`，便于播放地址变化后恢复到同一集。

```json
{
  "id": "example-embedded-series",
  "name": "内嵌剧集示例",
  "host": "https://example.com",
  "contentType": "video",
  "enableSearch": false,
  "recommendUrl": "/api/series/feed",
  "recommendFeed": {
    "list": "@json:$.items[*]",
    "id": "@json:$.id",
    "title": "@json:$.title",
    "poster": "@json:$.poster",
    "media": "@json:$.preview",
    "episodes": {
      "list": "@json:$.episodes[*]",
      "id": "@json:$.id",
      "title": "@json:$.title",
      "media": "@json:$.media"
    }
  }
}
```

## 详情页返回正片或全集

如果推荐响应只包含预览或部分剧集，用作品 `url` 加现有的 `chapter*` 字段取得完整目录。下面假设详情 API 用 `videos` 返回正片条目，每个条目指向一个单集播放信息 API。

```json
{
  "id": "example-preview-with-details",
  "name": "预览与正片示例",
  "host": "https://example.com",
  "contentType": "video",
  "enableSearch": false,
  "recommendUrl": "/api/movies/feed",
  "recommendFeed": {
    "list": "@json:$.items[*]",
    "id": "@json:$.id",
    "title": "@json:$.title",
    "url": "@json:$.detailUrl",
    "poster": "@json:$.poster",
    "media": "@json:$.preview"
  },
  "chapterList": "@json:$.videos[*]",
  "chapterName": "@json:$.title",
  "chapterResult": "@json:$.url",
  "contentItems": "@json:$.media"
}
```

`chapterUrl` 留空时直接请求作品 `url`。目录 API 地址需要转换时，用 `chapterUrl` 构造请求。没有预览时，客户端取得目录后播放第一集。配置预览时，目录可独立加载和重试，预览和正片进度分别记录。目录只有一条正片时显示「观看完整版」，有两集及以上时显示「观看全剧」。只提供一条完整直播放源时无需这两个入口。

## 续批与验证

- `recommendFeed.nextRequest` 留空时只请求首批。它可提取下一批完整地址，也可用 `@js:` 读取当前响应 `result`，返回 URL、请求对象或 `null`。同源续批继承首批的请求头，续批配置可覆盖。HTTP 方法和请求体由续批规则指定。
- 空批次或整个批次都是重复作品时，只要仍有新请求就可以沿游标继续。一次加载最多尝试三批，重复请求会结束续批。接口每次返回随机内容，也需要让每批请求可区分，例如由接口支持的游标或分页参数产生不同请求。
- 验证实际响应中作品 ID、剧集 ID 和链接的稳定性。检查首批、空批带游标、重复游标、单片完整版入口和按需目录。离线校验只能验证规则结构。
