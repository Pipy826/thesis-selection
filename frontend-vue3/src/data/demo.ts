import type { Activity, MajorOption, StudentProfile, Topic } from '@/types';

export const activity: Activity = {
  title: '2026届本科毕业论文选题',
  school: '信息技术学院',
  openAt: '2026-08-10 09:00',
  deadline: '2026-08-18 18:00',
  status: 'ongoing',
  progress: 64
};

export const studentProfile: StudentProfile = {
  name: '张三',
  studentNo: '20260001',
  college: '信息技术学院',
  major: '数据科学与大数据技术',
  grade: '2022级'
};

export const majorOptions: MajorOption[] = [
  {
    name: '数据科学与大数据技术',
    description: '面向数据处理、数据分析、智能应用等方向题目。'
  },
  {
    name: '信息安全',
    description: '面向系统安全、密码应用、安全开发等方向题目。'
  },
  {
    name: '网络安全与执法',
    description: '面向网络治理、取证分析、安全实践等方向题目。'
  },
  {
    name: '信息安全（含专升本）',
    description: '面向信息安全及专升本培养方案对应题目。'
  },
  {
    name: '不限专业',
    description: '查看对当前学院学生开放的跨专业通用题目。'
  }
];

export const topics: Topic[] = [
  { id: 1, title: '题目自拟', type: '自拟题', major: '不限专业', cap: 2, left: 2 },
  { id: 2, title: '朴素贝叶斯在垃圾短信过滤中的性能调优', type: '固定题', major: '不限专业', cap: 1, left: 1 },
  { id: 3, title: '基于时间序列分解的共享单车日均需求量预测——以永安数据为例', type: '固定题', major: '不限专业', cap: 1, left: 1 },
  { id: 4, title: '融合气象特征的LightGBM城市细粒度PM2.5浓度预测模型', type: '固定题', major: '不限专业', cap: 1, left: 1 },
  { id: 5, title: '豆瓣电影评论情感分析与票房关联度实证研究', type: '固定题', major: '不限专业', cap: 1, left: 1 },
  { id: 6, title: '融合病例文本与检验指标的糖尿病并发视网膜病变风险预测', type: '固定题', major: '不限专业', cap: 1, left: 1 },
  { id: 7, title: '基于多智能体协同的智能PPT生成平台的设计与实现', type: '固定题', major: '数据科学与大数据技术', cap: 1, left: 1 },
  { id: 8, title: '基于时空特征融合的共享单车需求预测研究', type: '固定题', major: '数据科学与大数据技术', cap: 2, left: 1 },
  { id: 9, title: '面向校园场景的知识图谱构建与问答应用', type: '固定题', major: '数据科学与大数据技术', cap: 2, left: 0 },
  { id: 10, title: 'Web应用常见漏洞检测与风险分析', type: '固定题', major: '信息安全', cap: 2, left: 2 },
  { id: 11, title: '基于日志行为的异常登录检测方法研究', type: '固定题', major: '信息安全', cap: 2, left: 1 },
  { id: 12, title: '网络攻击事件证据链整理与辅助分析工具', type: '固定题', major: '网络安全与执法', cap: 2, left: 1 },
  { id: 13, title: '移动应用权限风险评估与可视化分析', type: '固定题', major: '信息安全（含专升本）', cap: 2, left: 2 },
  { id: 14, title: '校园数据质量检测与问题追踪模块设计', type: '固定题', major: '不限专业', cap: 2, left: 0 }
];
