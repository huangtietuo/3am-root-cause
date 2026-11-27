// 由 tools/build_demo.py 自动生成，勿手改
var CASES_DATA = {
  "version": "1.0",
  "game": "凌晨三点 · 根因推理游戏",
  "cases": [
    {
      "id": "case-1",
      "title": "第 1 案 · 一夜 502",
      "difficulty": 1,
      "service": "order-service",
      "time_window": "02:31 – 02:58",
      "brief": "02:47 监控平台触发 P0 告警：order-service 的 HTTP 502 占比 38%，下单主链路受影响。你是当晚的 on-call 工程师。线索面板里有告警、日志、监控、变更记录和值班群的聊天消息——注意：并不是每条消息都可信。请圈出根因、标记关键证据、选择处置动作。",
      "clues": [
        {
          "id": "L1",
          "time": "02:47",
          "type": "alert",
          "title": "P0 告警：order-service HTTP 502 占比 38%",
          "body": "监控平台：order-service 网关 5xx 比例 2 分钟内由 0.3% 升至 38%，影响下单主链路。",
          "credibility": "high",
          "cred_note": "监控平台自动告警，数字可直接复核"
        },
        {
          "id": "L2",
          "time": "02:45",
          "type": "change",
          "title": "发布记录：order-service v2.3.0 全量发布完成",
          "body": "发布系统：v2.3.0 于 02:44 开始，02:45 全量完成。变更内容：下单接口新增优惠券校验，随发布单 #4182 携带一批配置。",
          "credibility": "high",
          "cred_note": "发布系统审计记录，含变更单号"
        },
        {
          "id": "L3",
          "time": "02:46",
          "type": "log",
          "title": "应用日志：数据库连接池耗尽",
          "body": "TimeoutError: get connection from pool timed out (active=20, max=20), waiting=173。持续刷屏，全集中在 order-service 实例。",
          "credibility": "high",
          "cred_note": "应用日志原文，关键字段可直接检索"
        },
        {
          "id": "L4",
          "time": "02:41",
          "type": "chat",
          "title": "值班群消息：'DBA 说刚重启了数据库主库'",
          "body": "值班群里有人转述：'DBA 那边说刚重启了数据库主库，是不是这个原因？'。没有工单号，没有截图。",
          "credibility": "low",
          "cred_note": "口述转述，无工单、无截图，未核实"
        },
        {
          "id": "L5",
          "time": "02:45",
          "type": "config",
          "title": "配置审计：db.pool.max 由 100 调整为 20",
          "body": "配置中心审计日志：随 v2.3.0 发布单 #4182，order-service 的 db.pool.max 由 100 调整为 20。",
          "credibility": "high",
          "cred_note": "配置中心审计日志，含发布单号"
        },
        {
          "id": "L6",
          "time": "02:47",
          "type": "metric",
          "title": "数据库监控：一切正常",
          "body": "数据库 CPU 12%，活跃连接 20/200，慢查询 0 条；订单 QPM 与昨日同期持平（-2%），无流量激增。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        },
        {
          "id": "L7",
          "time": "02:47",
          "type": "metric",
          "title": "下游监控：payment-service 正常",
          "body": "payment-service 成功率 99.98%，p99 延迟 122ms，无告警。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        }
      ],
      "options": [
        {
          "id": "A",
          "label": "数据库主库故障",
          "desc": "DBA 刚重启过主库，数据库出了问题",
          "support": [
            "L4"
          ],
          "contradict": [
            "L6"
          ],
          "note": "唯一支持它的是 L4 的群聊转述（低可信、无工单）；L6 显示数据库 CPU、连接数、慢查询全部正常，QPM 也无波动。"
        },
        {
          "id": "B",
          "label": "发布把连接池上限改小，连接耗尽",
          "desc": "随 v2.3.0 发布，db.pool.max 被调成了 20",
          "support": [
            "L3",
            "L5",
            "L2"
          ],
          "contradict": [],
          "note": "L5：连接池上限随发布被改为 20；L3：池已打满（active=20/20）并超时；L2：发布时间与故障爆发时间线吻合。"
        },
        {
          "id": "C",
          "label": "流量激增打满服务",
          "desc": "请求量暴涨，服务扛不住",
          "support": [],
          "contradict": [
            "L6"
          ],
          "note": "L6 显示订单 QPM 与昨日同期持平（-2%），流量平稳，没有激增的来源。"
        },
        {
          "id": "D",
          "label": "上游支付服务拖垮订单服务",
          "desc": "payment-service 超时，订单服务被拖挂",
          "support": [],
          "contradict": [
            "L7"
          ],
          "note": "L7 显示支付服务成功率 99.98%、p99 122ms，均正常。"
        }
      ],
      "actions": [
        {
          "id": "A",
          "label": "重启数据库主库",
          "correct": false,
          "note": "该动作针对'数据库故障'这个根因；本案 L6 显示数据库完全正常，重启主库只会制造第二次事故。"
        },
        {
          "id": "B",
          "label": "回滚 v2.3.0 发布",
          "correct": true,
          "note": "连接池上限是随发布单 #4182 带入的（L5），回滚立即恢复 max=100，是最快的止血方式。"
        },
        {
          "id": "C",
          "label": "对 order-service 扩容加机器",
          "correct": false,
          "note": "池上限是每实例的配置，加机器只是让更多实例各占 20 个连接，既不解决配置错误，还会加剧数据库连接压力。"
        },
        {
          "id": "D",
          "label": "清空 Redis 缓存",
          "correct": false,
          "note": "本案所有线索里没有任何缓存相关异常，该动作与根因无关。"
        }
      ],
      "answer": {
        "root_cause": "B",
        "evidence": [
          "L3",
          "L5"
        ],
        "action": "B"
      }
    },
    {
      "id": "case-2",
      "title": "第 2 案 · 无辜的发布",
      "difficulty": 2,
      "service": "product-detail",
      "time_window": "02:58 – 03:25",
      "brief": "03:12 告警：product-detail 页面 p99 达 4.1s、错误率 21%。值班群里第一反应是'刚发的版本把缓存干没了'。发布确实在故障窗口内，但时间线真的支持这个结论吗？请圈出根因、标记关键证据、选择处置动作。注意：这一案需要你先对齐各条线索的时间。",
      "clues": [
        {
          "id": "L1",
          "time": "03:12",
          "type": "alert",
          "title": "P0 告警：product-detail p99 4.1s、错误率 21%",
          "body": "监控平台：商品详情页 p99 由 180ms 升至 4.1s，错误率 21%，影响全站商品访问。",
          "credibility": "high",
          "cred_note": "监控平台自动告警"
        },
        {
          "id": "L2",
          "time": "03:14",
          "type": "metric",
          "title": "DB QPS 自 03:04 起从 1.2k 爬升至 14k，连接 480/500",
          "body": "数据库 QPS 自 03:04 开始持续爬升，03:10 后逼近连接池上限。爬升起点在 03:04，早于发布。",
          "credibility": "high",
          "cred_note": "监控平台，含完整时间序列"
        },
        {
          "id": "L3",
          "time": "03:13",
          "type": "metric",
          "title": "Redis 缓存命中率 92% → 11%",
          "body": "缓存命中率自 03:04 起骤降，与 DB QPS 爬升的时间完全一致。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        },
        {
          "id": "L4",
          "time": "03:02",
          "type": "log",
          "title": "缓存预热任务失败：warmup failed: 3/120 shards",
          "body": "预热任务 03:02 报错：3 个分片预热失败后任务直接退出，没有重试、没有兜底。",
          "credibility": "high",
          "cred_note": "任务调度平台日志"
        },
        {
          "id": "L5",
          "time": "03:00",
          "type": "log",
          "title": "118k 个缓存 key 被设为同一过期时间 03:10",
          "body": "运营后台批量刷新商品价格时未加随机抖动，118k 个 key 的 TTL 全部落在 03:10，到期后将同时失效。",
          "credibility": "high",
          "cred_note": "Redis 慢日志与 key 采样"
        },
        {
          "id": "L6",
          "time": "03:08",
          "type": "change",
          "title": "发布记录：product-detail v5.1.0 全量发布完成",
          "body": "发布系统：v5.1.0 于 03:08 全量完成。变更内容：详情页新增'猜你喜欢'样式模块，不涉及缓存与数据访问层。",
          "credibility": "high",
          "cred_note": "发布系统审计记录"
        },
        {
          "id": "L7",
          "time": "03:10",
          "type": "chat",
          "title": "值班群消息：'刚发的版本把缓存干没了吧'",
          "body": "群里有人猜测发版导致缓存失效，没有给出任何证据，其他人表示'不清楚'。",
          "credibility": "low",
          "cred_note": "口述猜测，无证据"
        },
        {
          "id": "L8",
          "time": "03:09",
          "type": "log",
          "title": "灰度实例（5%）运行无异常",
          "body": "v5.1.0 灰度的 5% 实例日志与老版本一致，无任何缓存或数据访问相关错误。",
          "credibility": "mid",
          "cred_note": "抽样日志，覆盖面有限，但方向与新版本无关"
        },
        {
          "id": "L9",
          "time": "03:13",
          "type": "metric",
          "title": "Redis 服务端一切正常",
          "body": "Redis CPU 18%、内存 41%，无驱逐、无重启记录——Redis 自己没有出事。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        }
      ],
      "options": [
        {
          "id": "A",
          "label": "发布 v5.1.0 引入缓存 bug",
          "desc": "新版本上线把缓存干没了（值班群的第一反应）",
          "support": [
            "L6",
            "L7"
          ],
          "contradict": [
            "L2",
            "L8"
          ],
          "note": "发布在 03:08（L6），而缓存命中率 03:04 就开始下降、DB QPS 同步爬升（L2、L3 的时间序列都在发布之前）；灰度实例无异常（L8）。L7 只是无人举证的猜测。时间线对不上，这是把'先后发生'当成了'因果'。"
        },
        {
          "id": "B",
          "label": "缓存集中过期 + 预热失败，请求击穿到数据库",
          "desc": "大量 key 同时到期，预热又没兜住，流量全部砸向 DB",
          "support": [
            "L3",
            "L4",
            "L5"
          ],
          "contradict": [],
          "note": "L5：118k 个 key 全部设定在 03:10 过期；L4：03:02 预热失败且无兜底；L3：命中率骤降与 L2 的 DB QPS 爬升时间一致。三段证据连成完整因果链。"
        },
        {
          "id": "C",
          "label": "Redis 实例宕机",
          "desc": "缓存服务挂了，请求直接穿透",
          "support": [],
          "contradict": [
            "L9"
          ],
          "note": "L9 显示 Redis CPU、内存平稳、无驱逐无重启——Redis 是'被绕过'，不是'挂了'。"
        },
        {
          "id": "D",
          "label": "恶意刷量 / 爬虫突击",
          "desc": "流量被恶意放大",
          "support": [],
          "contradict": [],
          "note": "事件期间总请求量平稳，DB 上多出来的 13k QPS 全部来自原本命中缓存的正常读流量被放大（1.2k→14k），没有新增流量来源，也不是刷量形态。"
        }
      ],
      "actions": [
        {
          "id": "A",
          "label": "回滚 v5.1.0",
          "correct": false,
          "note": "发布是无辜的（L2 时间序列、L8 灰度日志），回滚不会恢复缓存命中率，故障会持续。"
        },
        {
          "id": "B",
          "label": "立即重新预热缓存，并给过期时间加随机抖动",
          "correct": true,
          "note": "直接恢复命中率、拆掉'集中过期'这颗雷（针对 L4、L5），止血与防复发一体。"
        },
        {
          "id": "C",
          "label": "对数据库紧急扩容",
          "correct": false,
          "note": "DB 只是接住了被放大的流量。缓存命中率不恢复，扩容只是推迟打满的时间。"
        },
        {
          "id": "D",
          "label": "重启 Redis",
          "correct": false,
          "note": "Redis 本身完全正常（L9），重启反而会清空剩余缓存，造成第二轮雪崩。"
        }
      ],
      "answer": {
        "root_cause": "B",
        "evidence": [
          "L3",
          "L4",
          "L5"
        ],
        "action": "B"
      }
    },
    {
      "id": "case-3",
      "title": "第 3 案 · 谁放大了风暴",
      "difficulty": 3,
      "service": "全站 API 网关",
      "time_window": "03:50 – 04:30",
      "brief": "04:05 告警：全站 API 错误率 15%，web 线程池排队 8000+。短信通道商 03:55 发布过延迟公告，值班群里有人说是'机房网络又抖了'。这一案的陷阱在于：出问题的东西不止一个，诱因和根因是两回事。请圈出根因（不是诱因）、标记关键证据、选择处置动作。",
      "clues": [
        {
          "id": "L1",
          "time": "04:05",
          "type": "alert",
          "title": "P0 告警：全站 API 错误率 15%，web 线程池排队 8000+",
          "body": "监控平台：网关层错误率 15%，多个核心服务 web 线程池排队超过 8000，请求大面积超时。",
          "credibility": "high",
          "cred_note": "监控平台自动告警"
        },
        {
          "id": "L2",
          "time": "04:06",
          "type": "metric",
          "title": "短信客户端重试调用量 ×40",
          "body": "sms-client 对下游的重试调用量自 03:58 起由 2/s 升至 85/s；同一业务请求平均被重试 6.2 次。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        },
        {
          "id": "L3",
          "time": "04:06",
          "type": "log",
          "title": "sms-client 大量 300ms 超时并触发自动重试",
          "body": "03:56 起出现大量 'connect timeout 300ms exceeded'，客户端按配置自动发起重试，未设间隔。",
          "credibility": "high",
          "cred_note": "应用日志原文"
        },
        {
          "id": "L4",
          "time": "03:52",
          "type": "config",
          "title": "配置审计：sms-client 重试上限 3 → 999，退避间隔 0",
          "body": "配置中心审计日志：某同学为'提高短信送达率'把 max_retries 由 3 改为 999，并把退避间隔设为 0，变更未走评审。",
          "credibility": "high",
          "cred_note": "配置中心审计日志"
        },
        {
          "id": "L5",
          "time": "03:55",
          "type": "notice",
          "title": "短信通道商公告：网关升级，延迟升至 400–900ms",
          "body": "通道商 03:55 发布公告：网关升级期间响应延迟升高，预计持续 1 小时。",
          "credibility": "mid",
          "cred_note": "外部公告，内容属实，但它只是诱因"
        },
        {
          "id": "L6",
          "time": "04:06",
          "type": "metric",
          "title": "短信网关成功率仍为 97%（只是变慢，没有挂）",
          "body": "升级期间短信网关请求成功率 97%，延迟 400–900ms——下游是'慢'，不是'死'。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        },
        {
          "id": "L7",
          "time": "04:05",
          "type": "log",
          "title": "线程 dump：82% 工作线程阻塞在 sms 调用上",
          "body": "线程转储显示 82% 的 web 工作线程 WAITING 于 sms-client 调用栈，线程池被'慢调用'占满。",
          "credibility": "high",
          "cred_note": "线程 dump 原文"
        },
        {
          "id": "L8",
          "time": "04:03",
          "type": "chat",
          "title": "值班群消息：'是不是机房网络又抖了'",
          "body": "群里有人凭感觉猜测机房网络抖动，没有给出任何数据。",
          "credibility": "low",
          "cred_note": "口述猜测，无证据"
        },
        {
          "id": "L9",
          "time": "04:06",
          "type": "metric",
          "title": "机房网络指标正常",
          "body": "机房内网延迟平稳，跨区丢包率 0.01%，无网络设备告警。",
          "credibility": "high",
          "cred_note": "监控平台，指标可复核"
        },
        {
          "id": "L10",
          "time": "04:07",
          "type": "log",
          "title": "支付回调因线程池排队被丢弃",
          "body": "部分支付回调处理超时被丢弃，需要事后补偿——风暴的影响面已经超出短信模块本身。",
          "credibility": "high",
          "cred_note": "应用日志原文"
        }
      ],
      "options": [
        {
          "id": "A",
          "label": "短信通道变慢（这是诱因，不是根因）",
          "desc": "通道商升级导致延迟升高",
          "support": [
            "L3",
            "L5"
          ],
          "contradict": [
            "L2",
            "L4"
          ],
          "note": "通道确实变慢（L5、L6），但'变慢'本身只会让短信慢一点；把故障放大成全站事故的是 999 次无退避重试（L4）——它把 1 倍调用放大成 40 倍（L2）。诱因不是根因。"
        },
        {
          "id": "B",
          "label": "无上限重试 + 零退避，把下游变慢放大成重试风暴",
          "desc": "300ms 超时触发 999 次无间隔重试，重试量 ×40 打满线程池",
          "support": [
            "L2",
            "L3",
            "L4"
          ],
          "contradict": [],
          "note": "L4：重试上限被改为 999 且退避为 0；L3：300ms 超时不断触发重试；L2：重试量放大 40 倍；L7：线程池被慢调用占满。因果链完整。"
        },
        {
          "id": "C",
          "label": "内存泄漏导致 OOM",
          "desc": "应用内存被打爆",
          "support": [],
          "contradict": [
            "L7"
          ],
          "note": "没有任何 OOM 记录；L7 的线程 dump 显示线程在等待 IO，不是在 GC。"
        },
        {
          "id": "D",
          "label": "机房网络故障",
          "desc": "网络抖动导致全站超时",
          "support": [
            "L8"
          ],
          "contradict": [
            "L9"
          ],
          "note": "L8 是低可信的群聊猜测；L9 显示机房网络各项指标正常。"
        }
      ],
      "actions": [
        {
          "id": "A",
          "label": "重启全部应用服务器",
          "correct": false,
          "note": "线程池被打满是重试放大造成的，放大器还在，重启后几秒内会再次被打满。"
        },
        {
          "id": "B",
          "label": "把重试上限改回 3，并加上指数退避",
          "correct": true,
          "note": "直接拆掉放大器（L4）。下游只是慢不是死（L6，成功率 97%），放大器撤掉后风暴自行消退。"
        },
        {
          "id": "C",
          "label": "短信通道切换备用供应商",
          "correct": false,
          "note": "可作为事后改进项，但当前通道成功率 97%（L6），切换耗时长，止不住眼前的血。"
        },
        {
          "id": "D",
          "label": "把 web 线程池扩容到 2 倍",
          "correct": false,
          "note": "放大器还在，扩容只是抬高水位，×40 的重试量很快会再次打满。"
        }
      ],
      "answer": {
        "root_cause": "B",
        "evidence": [
          "L2",
          "L3",
          "L4"
        ],
        "action": "B"
      }
    }
  ]
};
if (typeof window !== 'undefined') { window.CASES_DATA = CASES_DATA; }
if (typeof module !== 'undefined' && module.exports) { module.exports = CASES_DATA; }
