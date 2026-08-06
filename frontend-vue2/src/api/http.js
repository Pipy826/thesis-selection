import axios from 'axios';

const http = axios.create({
  baseURL: '/api',
  timeout: 10000
});

const businessMessageMap = [
  ['涓嶅瓨鍦', '记录不存在或已不可用'],
  ['涓嶅彲閫', '当前题目不可选择'],
  ['鏈彂甯', '当前选题活动未发布'],
  ['宸叉殏鍋', '当前选题活动已暂停'],
  ['宸茬粨鏉', '当前选题活动已结束'],
  ['灏氭湭寮', '当前选题活动尚未开始'],
  ['宸叉埅姝', '当前选题活动已截止'],
  ['宸叉弧', '题目名额已满'],
  ['鏈夋晥閿佸畾', '你已有临时锁定，请先确认或等待锁定释放'],
  ['宸茬粡瀹屾垚', '你已经完成选题'],
  ['涓撲笟鑼冨洿', '该题目不在你的可选专业范围内'],
  ['閿佸畾璁板綍', '锁定记录不存在或已失效'],
  ['閿佸畾宸插け鏁', '锁定已失效，请重新选择'],
  ['閿佸畾宸茶繃鏈', '锁定已过期，请重新选择'],
  ['鑷嫙棰', '自拟题需要填写论文题目'],
  ['寮€鏀炬椂闂', '开放时间必须早于截止时间'],
  ['鎴鏃堕棿宸茶繃', '截止时间已过，不能发布'],
  ['鍙戝竷鍓嶈嚦灏', '发布前至少需要一个已发布题目'],
  ['缂栧彿宸插瓨鍦', '编号已存在，请更换后重试']
];

function normalizeServerMessage(message, status) {
  if (!message) {
    const statusMessages = {
      400: '提交内容不符合要求，请检查后重试',
      401: '登录已过期，请重新登录',
      403: '没有权限执行该操作',
      404: '请求的资源不存在或接口未开放',
      409: '数据已被占用或发生冲突，请刷新后重试',
      422: '表单内容不完整或格式不正确',
      500: '服务器处理失败，请稍后重试'
    };
    return statusMessages[status] || '请求失败，请稍后重试';
  }
  const matched = businessMessageMap.find(([keyword]) => message.includes(keyword));
  return matched ? matched[1] : message;
}

http.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

http.interceptors.response.use(
  response => response.data,
  error => {
    if (error.code === 'ECONNABORTED') {
      return Promise.reject(new Error('请求超时，请检查网络或稍后重试'));
    }
    if (!error.response) {
      return Promise.reject(new Error('无法连接服务器，请确认后端服务已启动'));
    }

    const detail = error.response.data ? error.response.data.detail : '';
    const message = Array.isArray(detail)
      ? detail.map(item => `${(item.loc || []).slice(1).join('.') || '字段'}：${item.msg}`).join('；')
      : normalizeServerMessage(detail, error.response.status);

    if (error.response.status === 401) {
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
      if (window.location.hash !== '#/login') {
        window.location.hash = '#/login';
      }
    }
    return Promise.reject(new Error(message));
  }
);

export default http;
