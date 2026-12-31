# China’s robotics industry through 2026

## What makes the Chinese market distinctive?

### Takeaway

Industrial scale, a local component base and shared training facilities coexist. Installation data captures the first of these. It cannot establish broad humanoid autonomy. [IFR](https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally) [Shenzhen](https://www.sz.gov.cn/en_szgov/business/news/content/post_12148975.html) [Beijing](https://english.beijing.gov.cn/beijinginfo/sci/latesttrends/202504/t20250415_4065696.html?v%3Djt=)

### Cited Findings

- The International Federation of Robotics' September 2026 release reported approximately 354,000 industrial robots installed in China in 2025, up 20% and representing 59% of global additions. About 195,000 came from local manufacturers. Domestic suppliers grew unit volume by 15%, even as their share slipped from 57% to 55%. Japan installed 36,219 and India nearly 10,500. The world operating stock was roughly five million. — [IFR, World Robotics 2026](https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally)
- In April 2025 Shenzhen highlighted local suppliers for hands, optics, joint motors, reducers and machine vision, including Leadshine and Orbbec. — [Shenzhen municipal government](https://www.sz.gov.cn/en_szgov/business/news/content/post_12148975.html)
- In April 2025 Beijing documented over 100 humanoids in a shared centre with mock workshops and furnished rooms. The district supplied venues and funding. — [Beijing municipal government](https://english.beijing.gov.cn/beijinginfo/sci/latesttrends/202504/t20250415_4065696.html?v%3Djt=)
- A December 18, 2026 government-hosted account outlines plans for at least 100 key humanoid standards by 2028, covering components, computing, full systems, applications, foundations, safety and ethics. It reports over 40,000 humanoids produced in the first half of 2026. Its full-year estimate is a forecast and the standards count is a target. Production and installations measure different things. — [State Council website, Xinhua](https://english.www.gov.cn/news/202612/18/content_WS6b252929c6d00ca5f9a0f0af.html)

### Inferences

- A supplier cluster can shorten iteration if replacement components can be qualified quickly. Compare time to source a spare, time to recalibrate and worst-case downtime before inferring a cost advantage.
- A multi-tenant training facility could sell repeatable tests to manufacturers too small to build their own. Hold out unfamiliar sites and layouts. Keep the evaluation sets independent of the training teams.

### Gaps

- Comparable city-by-city component sourcing costs, paid utilisation and unsupervised hours are missing. Manufacturing a robot, selling it, installing it and recording a productive hour have distinct denominators.

## Which deployments warrant confidence?

### Takeaway

Start with fixed handoffs and observable outcomes. The Yangshan example combines site redesign and remote human control with automation. Automotive humanoid evidence ranges from short training runs to operator reports of regular production. [Shanghai](https://english.shanghai.gov.cn/en-Latest-WhatsNew/20260814/f4427a05be154fc4957a5f62d67d6f2e.html) [UBTECH](https://www.ubtrobot.com/en/humanoid/solutions/industry) [CATL](https://www.catl.com/en/news/6881.html)

### Cited Findings

- Shanghai reported in August 2026 that a digital twin coordinated 155 guided vehicles and 150 cranes. Automated and conventional trucks use separate levels. — [Shanghai municipal government](https://english.shanghai.gov.cn/en-Latest-WhatsNew/20260814/f4427a05be154fc4957a5f62d67d6f2e.html)
- Shanghai also reports that operators can maneuver cranes remotely, and that the terminal handled more than eight million twenty-foot equivalent units in 2025. — [Shanghai municipal government](https://english.shanghai.gov.cn/en-Latest-WhatsNew/20260814/f4427a05be154fc4957a5f62d67d6f2e.html)
- Geek+ describes a South China site that went live in 2016 with 121 robots bringing racks to people across 6,000 square metres. — [Geek+ · Chinese](https://www.geekplus.com/cn/casestudychinese/%E5%94%AF%E5%93%81%E4%BC%9A%E5%BC%95%E5%85%A5%E8%B4%A7%E5%88%B0%E4%BA%BA%E7%9A%84%E6%8B%A3%E9%80%89%E6%96%B9%E5%BC%8F%E6%8F%90%E9%AB%98%E6%8B%A3%E8%B4%A7%E6%95%88%E7%8E%87%E8%BF%913%E5%80%8D)
- JD describes 10,000 sorting robots and more than 80 lines at its Kunshan hub. Its reported peak exceeds 4.5 million parcels a day. — [JD.com](https://corporate.jd.com/news/jd-coms-jd-logistics-unveils-worlds-largest-intelligent-logistics-park-with-integrated-warehousing-and-sorting-capabilities/)
- Meituan reported 65 routes and over 740,000 cumulative commercial orders by November 2025 across cities including Shenzhen and Shanghai. — [Meituan · Chinese](https://www.meituan.com/news/NN260106200001758)
- Baidu reported driverless rides in Shenzhen in Q3 2026 and separately described testing on Hong Kong’s Airport Island. — [Baidu investor relations](https://ir.baidu.com/news-releases/news-release-details/baidu-announces-third-quarter-2026-results)
- UBTECH describes three weeks of Walker S Lite training at a single tote-loading station in a Zeekr warehouse. — [UBTECH](https://www.ubtrobot.com/en/humanoid/solutions/industry)
- In June 2026 CATL reported Galbot S1 working on module and battery pack lines. A wider service network was still a plan. — [CATL](https://www.catl.com/en/news/6881.html)
- Unitree distinguishes hardware configurations, calls for safe separation and warns that some example functions remain under development. — [Unitree](https://www.unitree.com/g1/)

### Inferences

- For a parcel operation, start with the label read, destination assignment, route reservation, physical discharge and independent scan. Send unreadable, duplicate or misrouted items to a staffed exception lane. Compare misroutes per thousand, queue age and labour minutes per accepted parcel.
- For a factory station, identify who owns the tote at each step. Log a handoff only after the receiving station confirms it. If a message disappears after release, reconcile the physical tote before retrying. Simulate a late shuttle, a dark barcode and an occupied destination.
- For mobility, quote performance per permitted route-hour at a given site. A cumulative order count cannot reveal weather exclusions, remote assistance or costs.

### Gaps

- Vendor case studies can establish what the company claims. Independent audits of availability, safety, full operating cost and support burden were generally absent. The cited CATL account does not establish actual sustained payload or the scale of worker substitution.

## What should builders elsewhere take from this?

### Takeaway

Actual work at scale can be narrow. BMW's measured sheet-metal trial and Amazon's traffic planning illustrate the value of clearly defined operations and site-level coordination. [BMW](https://www.press.bmwgroup.com/united-kingdom/article/detail/T0455876EN_GB/bmw-group-to-deploy-humanoid-robots-in-production-in-germany-for-the-first-time?language=en_GB) [Amazon](https://www.aboutamazon.com/news/operations/amazon-million-robots-ai-foundation-model)

### Cited Findings

- BMW says Figure 02 positioned more than 90,000 sheet-metal parts in about 1,250 operating hours during a 2025 Spartanburg pilot. — [BMW Group](https://www.press.bmwgroup.com/united-kingdom/article/detail/T0455876EN_GB/bmw-group-to-deploy-humanoid-robots-in-production-in-germany-for-the-first-time?language=en_GB)
- Amazon reported deploying its millionth robot in June 2025 across a network of more than 300 facilities and introduced DeepFleet for traffic coordination. — [Amazon](https://www.aboutamazon.com/news/operations/amazon-million-robots-ai-foundation-model)
- An October 2026 dataset varies the initial state of a task. To leave three full bottles in a minibar, the robot must count what is already there. — [AGIBOT](https://www.agibot.com/news/newsroom/post-129)
- The 2026 AGIBOT competition used real robots as part of its evaluation, beyond simulation. This is evidence of an evaluation method. — [AGIBOT, June 2026](https://www.agibot.com/news/newsroom/agibot-world-challenge-2026-advances-emb-73)

### Inferences

- A practical startup could sell an independent acceptance harness for changes in camera placement, tooling, policy models and work orders. The buyer is a site quality lead. Price a qualification run against downtime avoided. Reject the idea if it does not catch failures missed by existing commissioning tests.
- A second opportunity is a handoff service across vendors. Begin at one transfer point with a job ID, item ID, resource reservation, material-presence check, timeout and named recovery owner. A local controller must retain safety authority. Measure duplicate transfers, unresolved holds and manual interventions per thousand.
- For a 2032 stress test, suppose a million robots each request human review once a day. At five minutes a case, that is about 83,333 staff-hours per day before peaks or breaks. Even a hundredfold reduction leaves roughly 833 staff-hours. This is illustrative arithmetic, independent of capability forecasts. Correlated failures after a software release can overwhelm average-capacity plans. Stagger updates, test a rollback, rehearse a queue surge and keep a local safe state available.

### Gaps

- A hundredfold improvement in a model benchmark does not specify a change in intervention rates. No estimate above is an industry forecast. Validate assumptions with a measured site baseline and a concurrent incident drill.
