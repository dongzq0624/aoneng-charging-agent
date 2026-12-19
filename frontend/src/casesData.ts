export interface CaseProject {
  title: string;
  location: string;
  image: string;
  /** wide=横跨2列的多图拼图；feature=横跨2列2行的大图卡片 */
  layout?: 'wide' | 'feature';
}

export interface CaseCategory {
  key: string;
  label: string;
  projects: CaseProject[];
}

export const CASE_CATEGORIES: CaseCategory[] = [
  {
    key: 'charging',
    label: '充电产品体系',
    projects: [
      {
        title: '嘉兴市崇福南区皮毛市场群充站',
        location: '浙江',
        image: '/images/cases/charging/01.jpg',
      },
      {
        title: '长张高速宁乡服务区液冷超充示范站',
        location: '湖南',
        image: '/images/cases/charging/02.jpg',
      },
      {
        title: '国网陕西黄陵服务区充电站',
        location: '陕西',
        image: '/images/cases/charging/03.jpg',
      },
      {
        title: '金华义乌首座西景未来液冷超充站',
        location: '浙江',
        image: '/images/cases/charging/04.jpg',
      },
      {
        title: '河南商丘公交枢纽充电站',
        location: '河南',
        image: '/images/cases/charging/05.jpg',
      },
      {
        title: '浦东新区上海迪士尼停车场充电站',
        location: '上海',
        image: '/images/cases/charging/06.jpg',
      },
      {
        title: '莱阳市交通运输局城铁莱阳客运枢纽客运站充电站',
        location: '山东',
        image: '/images/cases/charging/07.jpg',
      },
      {
        title: '国网山东青岛城阳北汽新能源充电站',
        location: '山东',
        image: '/images/cases/charging/08.jpg',
      },
      {
        title: '临夏百世利停车场新能源汽车充电站',
        location: '甘肃',
        image: '/images/cases/charging/09.jpg',
      },
      {
        title: '奉贤区南奉公路6600号（中心医院）充电站',
        location: '上海',
        image: '/images/cases/charging/10.jpg',
      },
      {
        title: '太原市山西交控武宿快速充电站',
        location: '山西',
        image: '/images/cases/charging/11.jpg',
      },
      {
        title: '金华义乌电力大厦新能源汽车群充站',
        location: '浙江',
        image: '/images/cases/charging/12.jpg',
      },
      {
        title: '湖南电动汽车服务公司长沙湘江壹号充电站',
        location: '湖南',
        image: '/images/cases/charging/13.jpg',
      },
      {
        title: '奥能莆田快来充汽车充电站',
        location: '福建',
        image: '/images/cases/charging/14.jpg',
      },
      {
        title: '白银供电公司会宁西雁山国网汽车充电站',
        location: '甘肃',
        image: '/images/cases/charging/15.jpg',
      },
      {
        title: '鄂尔多斯市景馨花园社区充电站',
        location: '内蒙古',
        image: '/images/cases/charging/16.jpg',
      },
      {
        title: '兰州市国家电投甘肃智慧综合能源莫高站',
        location: '甘肃',
        image: '/images/cases/charging/17.jpg',
      },
      {
        title: 'G30连霍高速永登服务区（武威方向）充电站',
        location: '甘肃',
        image: '/images/cases/charging/18.jpg',
      },
      {
        title: '国网临夏供电公司金泰广场超充站',
        location: '甘肃',
        image: '/images/cases/charging/19.jpg',
      },
      {
        title: '万宁市兴隆热带植物园充电站',
        location: '海南',
        image: '/images/cases/charging/20.jpg',
      },
    ],
  },
  {
    key: 'heavy_truck',
    label: '重卡充电项目',
    projects: [
      {
        title: '建德海螺水泥有限公司重卡充电站',
        location: '浙江',
        image: '/images/cases/heavy_truck/01.jpg',
        layout: 'wide',
      },
      {
        title: '江山枫林重卡充电站',
        location: '浙江',
        image: '/images/cases/heavy_truck/02.jpg',
        layout: 'wide',
      },
      {
        title: '新融城重卡专用充电站',
        location: '河南',
        image: '/images/cases/heavy_truck/03.jpg',
      },
      {
        title: '江山无水港物流园重卡充电站',
        location: '浙江',
        image: '/images/cases/heavy_truck/04.jpg',
      },
      {
        title: '采材宝新能源重卡补能站',
        location: '深圳',
        image: '/images/cases/heavy_truck/05.jpg',
        layout: 'wide',
      },
      {
        title: '清新绿能重卡充电站',
        location: '山西',
        image: '/images/cases/heavy_truck/06.jpg',
      },
      {
        title: '济宁山海重卡兆瓦群充站',
        location: '山东',
        image: '/images/cases/heavy_truck/07.jpg',
      },
    ],
  },
  {
    key: 'pv_storage',
    label: '光储充一体化项目',
    projects: [
      {
        title: '国网甘肃电力兰州安宁桃树村综合能源光储充站',
        location: '甘肃',
        image: '/images/cases/pv_storage/01.jpg',
      },
      {
        title: '中石油甘肃莫高昆仑网电光储充站',
        location: '甘肃',
        image: '/images/cases/pv_storage/02.jpg',
      },
      {
        title: '杭州市莫干山路超级“光储充换”五星示范站项目',
        location: '浙江',
        image: '/images/cases/pv_storage/09.jpg',
        layout: 'feature',
      },
      {
        title: '惠州市博罗县隆发光储充一体化站',
        location: '广东',
        image: '/images/cases/pv_storage/03.jpg',
      },
      {
        title: '聊城市莘县执法局光储充一体化站',
        location: '山东',
        image: '/images/cases/pv_storage/04.jpg',
      },
      {
        title: '广德市新能源产业园光储充一体化站',
        location: '安徽',
        image: '/images/cases/pv_storage/05.jpg',
        layout: 'wide',
      },
      {
        title: '金华义乌首座未来乡村光储充一体化充电站',
        location: '浙江',
        image: '/images/cases/pv_storage/06.jpg',
        layout: 'wide',
      },
      {
        title: '国网长胜供电所新型电力系统“零碳”台区',
        location: '宁夏',
        image: '/images/cases/pv_storage/07.jpg',
        layout: 'wide',
      },
      {
        title: '铜陵市郊区光储充一体化超级充电示范站',
        location: '安徽',
        image: '/images/cases/pv_storage/08.jpg',
        layout: 'wide',
      },
    ],
  },
  {
    key: 'overseas',
    label: '海外充电桩项目',
    projects: [
      {
        title: '德国光储充一体化充电站',
        location: '德国',
        image: '/images/cases/overseas/01.jpg',
      },
      {
        title: '土耳其工程车充电桩项目',
        location: '土耳其',
        image: '/images/cases/overseas/02.jpg',
      },
      {
        title: '德国欧标直流充电站',
        location: '德国',
        image: '/images/cases/overseas/03.jpg',
      },
      {
        title: '新西兰欧标直流充电站',
        location: '新西兰',
        image: '/images/cases/overseas/04.jpg',
      },
      {
        title: '泰国素万纳普国际机场充电站',
        location: '泰国',
        image: '/images/cases/overseas/05.jpg',
      },
      {
        title: '沙特王室直流充电站',
        location: '沙特阿拉伯',
        image: '/images/cases/overseas/06.jpg',
      },
      {
        title: '以色列欧标移动直流充电站',
        location: '以色列',
        image: '/images/cases/overseas/07.jpg',
      },
      {
        title: '印度交流桩充电站',
        location: '印度',
        image: '/images/cases/overseas/08.jpg',
      },
    ],
  },
];
