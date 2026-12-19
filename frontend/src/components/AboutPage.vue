<script setup lang="ts">
import { BankOutlined, GlobalOutlined, TrophyOutlined } from '@ant-design/icons-vue';

const HIGHLIGHTS = [
  { value: '2000', label: '成立于杭州' },
  { value: '320+', label: '现有员工' },
  { value: '48%+', label: '专业技术人员占比' },
  { value: '50+', label: '业务覆盖国家和地区' },
  { value: '1800+', label: '充电站总数' },
];

const STATS = [
  { value: '50+', label: '国家和地区' },
  { value: '820+', label: '运营盟友' },
  { value: '150+', label: '荣誉资质和专利' },
  { value: '1800+', label: '充电站总数' },
  { value: '6.5万+', label: '充电枪总数' },
  { value: '8.5亿+', label: '平台充电总度数' },
];

const CULTURE = [
  { title: '精益求精', subtitle: 'Constantly strive for excellence' },
  { title: '不断创新', subtitle: 'Constantly innovate' },
  { title: '以客户为中心', subtitle: 'Customer-centric' },
];

const PATENTS = [
  { value: '15+', label: '发明专利' },
  { value: '70+', label: '实用新型' },
  { value: '15+', label: '外观专利' },
  { value: '70+', label: '软件著作权' },
  { value: '10+', label: '软件产品' },
];

const HONORS = [
  '中国最具竞争力充电设施品牌 10 强',
  '中国最具竞争力充换电行业 10 强',
  '中国最具竞争力光伏行业品牌 10 强',
  '中国大功率充电设施充电技术领跑企业',
];

const QUALIFICATIONS = [
  '国家级高新技术企业',
  '国家级专精特新“小巨人”企业',
  '杭州滨江区瞪羚企业',
  '承装（修、试）电力设施四级资质',
  '建筑工程施工总承包二级资质',
  '电力工程施工总承包二级资质',
  '消防设施工程专业承包二级资质',
  'ISO9001 / ISO14001 / ISO45001 体系认证',
];

const MILESTONES = [
  { year: '2000', event: '奥能成立' },
  { year: '2002', event: '通过 ISO 9001:2000 质量管理体系认证' },
  { year: '2003', event: 'EPS 应急电源向用户供货' },
  { year: '2005', event: 'EPS 应急电源产品获国家公安部认证' },
  { year: '2006', event: '获中国质量评价中心质量信用等级 AAA 证书' },
  { year: '2008', event: '认定为国家高新技术企业、浙江软件企业省级研发中心' },
  { year: '2009', event: '交直流一体化不间断电源系统通过开普检验' },
  { year: '2010', event: '认定为国家火炬计划、浙江省科技成果转化单位' },
  { year: '2013', event: '省股权交易中心挂牌，更名为“杭州奥能电源设备股份有限公司”' },
  { year: '2014', event: '安徽省国网充电桩中标 1100 万元' },
  { year: '2015', event: '国家火炬计划企业，国网中标 7387 万元' },
  { year: '2016', event: '省高新技术企业研发中心，国网中标 7306 万元' },
  { year: '2017', event: '通过环境管理体系、职业健康安全管理体系认证' },
  { year: '2018', event: '获浙江省名牌产品称号，成立海外事业部加速国际业务' },
  { year: '2020', event: '推出光储充换一体化智慧能源解决方案' },
  { year: '2023', event: '参与《光储充检一体化智能充电站建设规范》标准制定' },
  { year: '2024', event: '行业领先“移动充储机器人”项目落地' },
  { year: '2025', event: '承接落地枣庄零碳园区源网荷储一体化项目' },
  { year: '2026', event: '协助各地方政府全面建设零碳园区' },
];

const GLOBAL_BASES = [
  '美国 · 西雅图',
  '泰国 · 曼谷',
  '土耳其 · 伊斯坦布尔',
  '德国 · 慕尼黑',
  '印度 · 班加罗尔',
  '希腊',
];

const DOMESTIC_AREAS = [
  { area: '华东地区', provinces: '浙江、江苏、福建、山东' },
  { area: '华中地区', provinces: '河南、湖北、湖南' },
  { area: '华北地区', provinces: '北京、山西、内蒙古' },
  { area: '华南地区', provinces: '广东、广西、海南' },
  { area: '东北地区', provinces: '辽宁' },
  { area: '西南地区', provinces: '四川、重庆、贵州、云南' },
  { area: '西北地区', provinces: '陕西、宁夏、甘肃、新疆' },
  { area: '港澳台', provinces: '香港' },
];

const CORE_SYSTEMS = [
  { name: '营销系统', desc: '高素质海内外营销人员与全球服务网络，提供及时的购买信息与配置方案' },
  { name: '制造系统', desc: '拥有 7 大独立生产区，采用国际先进与国内成熟一流水平设备，保障产品品质' },
  { name: '客服系统', desc: '庞大售后服务团队，快速响应，提供跟踪服务、设备服务与用户培训服务' },
  { name: '研发系统', desc: '多名高等技术人才专注新能源基础设施产品研发，提供系统解决方案' },
  { name: '工程系统', desc: '专业充电桩安装团队，提供方案设计、工程设计、工艺设计与系统集成服务' },
];
</script>

<template>
  <div class="capacity-tab">
    <div class="capacity-main">
      <section class="capacity-hero">
        <span class="hero-eyebrow"><BankOutlined /> ABOUT AONENG</span>
        <h1>走进<em>奥能</em></h1>
        <p>
          杭州奥能电源设备有限公司成立于 2000 年，总部位于杭州，秉承“以客户为中心”的理念、
          “精益求精”的态度与“不断创新”的追求，致力于为客户提供优质的充电产品与一流的服务。
        </p>
        <div class="capacity-hero__chips">
          <span v-for="item in HIGHLIGHTS" :key="item.label">{{ item.label }} · {{ item.value }}</span>
        </div>
      </section>

      <section class="about-stats">
        <div v-for="stat in STATS" :key="stat.label" class="about-stat">
          <strong>{{ stat.value }}</strong>
          <span>{{ stat.label }}</span>
        </div>
      </section>

      <section class="about-board">
        <div class="about-section">
          <h2><BankOutlined /> 公司介绍</h2>
          <p>
            杭州奥能电源设备有限公司（Hangzhou Aoneng Power Supply Equipment Co., Ltd.）成立于 2000 年，
            总部位于杭州，现有员工 320 余人，其中专业技术人员占员工总数的 48% 以上，是国家电网配套设施生产制造和充电桩制造的国家级高新技术企业、
            国家级专精特新“小巨人”企业以及杭州滨江区瞪羚企业。
          </p>
          <p>
            公司充电桩产品线丰富，覆盖两轮电动自行车、三轮快递物流车、乘用车、大巴车、重卡、矿卡等车辆的充换电，乃至船舶补电，
            并已通过 ISO45001、ISO9001、ISO14001 等体系认证；美标、欧标、日标、国标充电桩产品与车载充电机系列产品取得 ETL、CE、TR25 等行业检测认证，
            核心产品软硬件均为公司自主设计、自主研发和自主生产。
          </p>
          <p>
            聚焦绿色出行生态链，奥能电源集研发、生产、销售、服务于一体，构建“风光储充/换（检）”一体化智慧能源解决方案，
            实现供需精准匹配与闭环运行，打造行业领先的配套设施供应商，赋能智慧出行。
          </p>
        </div>

        <div class="about-section">
          <h2><TrophyOutlined /> 企业文化</h2>
          <div class="about-culture">
            <div v-for="item in CULTURE" :key="item.title" class="about-culture__item">
              <strong>{{ item.title }}</strong>
              <span>{{ item.subtitle }}</span>
            </div>
          </div>
          <p class="about-motto">畅享智慧绿色能源 · 奥能低碳智慧能源</p>
        </div>

        <div class="about-section">
          <h2><TrophyOutlined /> 荣誉与证书</h2>
          <div class="about-patents">
            <div v-for="item in PATENTS" :key="item.label" class="about-patent">
              <strong>{{ item.value }}</strong>
              <span>{{ item.label }}</span>
            </div>
          </div>
          <div class="about-columns">
            <div>
              <h3>行业荣誉</h3>
              <ul class="about-list">
                <li v-for="item in HONORS" :key="item">{{ item }}</li>
              </ul>
            </div>
            <div>
              <h3>企业资质与认证</h3>
              <ul class="about-list">
                <li v-for="item in QUALIFICATIONS" :key="item">{{ item }}</li>
              </ul>
            </div>
          </div>
        </div>

        <div class="about-section">
          <h2><TrophyOutlined /> 技术研发优势</h2>
          <div class="about-columns">
            <div>
              <p>
                作为国家级高新技术企业，公司拥有完善的研发和制造系统，现有员工 320 余人，专业技术人员占比 48% 以上。
                研发中心分为五大事业部，每个事业部下设软件研发组、硬件研发组、结构设计组、电气设计组及软件测试组。
              </p>
              <p>
                公司曾承接浙江省无线充电重大项目，并与浙江大学共同承担区域内分布式充电桩充电过程均匀性研究、
                区域内 V2G 充电桩对配电网的影响及协同控制策略研究、区域内分布式光伏出力预测、
                基于电力负载均衡的充电桩布局算法国家重点工程等多项课题。
              </p>
            </div>
            <div>
              <h3>核心技术方向</h3>
              <ul class="about-list">
                <li>智慧充电与光储充换一体化系统解决方案</li>
                <li>大功率柔性群充、移动充储机器人与智慧储充车</li>
                <li>充电设施云平台与运营赋能</li>
                <li>V2G 车网互动、分布式光伏与负荷均衡调度</li>
              </ul>
            </div>
          </div>
        </div>

        <div class="about-section">
          <h2><GlobalOutlined /> 全球化布局</h2>
          <p>
            聚焦绿色出行生态链，奥能电源以市场需求为导向，深耕国内市场并建立全球合作伙伴关系，
            业务覆盖 50+ 国家和地区。
          </p>
          <div class="about-columns">
            <div>
              <h3>海外布局</h3>
              <div class="about-pills">
                <span v-for="item in GLOBAL_BASES" :key="item">{{ item }}</span>
              </div>
            </div>
            <div>
              <h3>四大生产基地 · 国内业务布局</h3>
              <div class="about-areas">
                <span v-for="item in DOMESTIC_AREAS" :key="item.area">
                  <strong>{{ item.area }}</strong>{{ item.provinces }}
                </span>
              </div>
            </div>
          </div>
          <h3 class="about-subtitle">五大核心系统</h3>
          <div class="about-systems">
            <div v-for="item in CORE_SYSTEMS" :key="item.name" class="about-system">
              <strong>{{ item.name }}</strong>
              <span>{{ item.desc }}</span>
            </div>
          </div>
        </div>

        <div class="about-section">
          <h2><TrophyOutlined /> 发展历程</h2>
          <div class="about-timeline">
            <div v-for="item in MILESTONES" :key="item.year + item.event" class="about-timeline__item">
              <strong>{{ item.year }}</strong>
              <span>{{ item.event }}</span>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
