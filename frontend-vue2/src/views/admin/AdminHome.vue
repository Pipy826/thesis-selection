<template>
  <div class="admin-wrap">
    <div class="admin-app">
      <aside class="admin-side">
        <div class="admin-logo"><span class="logo-mark">论</span><span>毕业论文选题管理</span></div>
        <nav class="admin-nav">
          <button :class="['admin-nav-item', { active: activePage === 'publish' }]" @click="switchAdminPage('publish')"><i class="el-icon-setting" />选题发布</button>
          <button :class="['admin-nav-item', { active: activePage === 'topics' }]" @click="switchAdminPage('topics')"><i class="el-icon-tickets" />题目管理</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-student-progress' })"><i class="el-icon-user" />学生进度</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-results' })"><i class="el-icon-data-analysis" />选题结果</button>
        </nav>
        <div class="admin-side-bottom">轻量直接选题模式<br>发布活动 → 导入题目 → 学生选题 → 导出结果</div>
      </aside>

      <main class="admin-main" v-loading="loading">
        <header class="admin-top">
          <div class="breadcrumb"><span>教学管理</span><span>/</span><b>{{ activePage === 'publish' ? '选题发布' : '题目管理' }}</b></div>
          <div class="admin-user"><span>网络空间安全学院管理员</span><div class="admin-avatar">管</div><button class="admin-logout" @click="logoutAndGo">退出</button></div>
        </header>

        <section class="admin-content">
          <template v-if="activePage === 'publish'">
            <div class="admin-page-head">
              <div><h2>选题发布</h2><p>持续管理当前选题活动，配置可随时保存，发布状态可暂停或重新发布</p></div>
              <div class="admin-actions"><button class="admin-btn" @click="loadAll"><i class="el-icon-refresh" />刷新</button></div>
            </div>

            <div class="admin-card publish-status-card">
              <div class="publish-status-main"><span class="publish-status-icon"><i class="el-icon-setting" /></span><div><div class="publish-status-title">{{ activityForm.name }}</div><div class="publish-status-meta">{{ statusDescription }}<br>{{ formatDate(activityForm.open_at) }} 至 {{ formatDate(activityForm.close_at) }}</div></div></div>
              <div class="publish-status-side"><div class="publish-status-label">当前活动状态</div><span class="publish-status-value" :class="activityForm.status">{{ statusLabel }}</span></div>
            </div>

            <div class="admin-kpis">
              <div class="admin-card kpi"><div class="kpi-top">已发布题目<span class="kpi-icon"><i class="el-icon-tickets" /></span></div><div class="kpi-value">{{ progress ? progress.topic_count : 0 }}</div><div class="kpi-foot">学生端可见题目</div></div>
              <div class="admin-card kpi"><div class="kpi-top">题目总容量<span class="kpi-icon"><i class="el-icon-s-grid" /></span></div><div class="kpi-value">{{ progress ? progress.capacity_total : 0 }}</div><div class="kpi-foot">当前已配置容量</div></div>
              <div class="admin-card kpi"><div class="kpi-top">临时锁定<span class="kpi-icon"><i class="el-icon-time" /></span></div><div class="kpi-value">{{ progress ? progress.locked_total : 0 }}</div><div class="kpi-foot">5分钟自动释放</div></div>
              <div class="admin-card kpi"><div class="kpi-top">剩余总名额<span class="kpi-icon"><i class="el-icon-data-analysis" /></span></div><div class="kpi-value">{{ progress ? progress.remaining_total : 0 }}</div><div class="kpi-foot">实时计算</div></div>
            </div>

            <div class="settings-grid">
              <div class="admin-card form-card">
                <div class="form-grid">
                  <div class="form-item full"><label class="form-label">选题名称</label><el-input v-model="activityForm.name" size="small" /></div>
                  <div class="form-item"><label class="form-label">活动编码</label><el-input v-model="activityForm.code" size="small" /></div>
                  <div class="form-item"><label class="form-label">年级</label><el-input v-model="activityForm.grade" size="small" /></div>
                  <div class="form-item"><label class="form-label">开放时间</label><el-date-picker v-model="activityForm.open_at" type="datetime" format="yyyy-MM-dd HH:mm:ss" size="small" style="width:100%" /></div>
                  <div class="form-item"><label class="form-label">截止时间</label><el-date-picker v-model="activityForm.close_at" type="datetime" format="yyyy-MM-dd HH:mm:ss" size="small" style="width:100%" /></div>
                  <div class="form-item full"><label class="form-label">选题说明</label><el-input v-model="activityForm.description" type="textarea" :rows="3" size="small" /></div>
                </div>
                <div class="form-actions">
                  <button class="admin-btn" @click="saveActivity">保存配置</button>
                  <button v-if="activityForm.status === 'draft' || activityForm.status === 'paused' || activityForm.status === 'ended'" class="admin-btn primary" @click="confirmPublish">{{ publishButtonText }}</button>
                  <button v-if="activityForm.status === 'published'" class="admin-btn" @click="pauseCurrentActivity">暂停</button>
                  <button v-if="activityForm.status === 'paused'" class="admin-btn primary" @click="resumeCurrentActivity">恢复</button>
                  <button v-if="activityForm.status === 'published' || activityForm.status === 'paused'" class="admin-btn danger" @click="endCurrentActivity">结束</button>
                </div>
              </div>
              <div class="admin-card simple-panel">
                <h3>发布前检查</h3>
                <div class="publish-check-list">
                  <div class="publish-check"><span class="publish-check-icon"><i class="el-icon-check" /></span><div class="publish-check-main"><div class="publish-check-title">已发布题目</div><div class="publish-check-desc">至少需要发布1个题目</div></div><div class="publish-check-value">{{ topics.length }} 个</div></div>
                  <div class="publish-check"><span class="publish-check-icon"><i class="el-icon-user" /></span><div class="publish-check-main"><div class="publish-check-title">锁题规则</div><div class="publish-check-desc">学生锁定后完成唯一一次确认</div></div><div class="publish-check-value">5 分钟</div></div>
                <div class="publish-check"><span class="publish-check-icon"><i class="el-icon-date" /></span><div class="publish-check-main"><div class="publish-check-title">开放时间</div><div class="publish-check-desc">开放时间必须早于截止时间</div></div><div class="publish-check-value">{{ timeValid ? '有效' : '需修改' }}</div></div>
                </div>
              </div>
            </div>
            <div class="admin-card table-card publish-history-card">
              <div class="table-tools"><div class="left">发布历史记录</div><div class="right">共 {{ publishHistory.length }} 条记录</div></div>
              <table class="data-table">
                <thead><tr><th>时间</th><th>操作人</th><th>操作</th><th>状态变化</th><th>说明</th></tr></thead>
                <tbody>
                  <tr v-for="item in pagedPublishHistory" :key="item.id">
                    <td>{{ formatDate(item.created_at) }}</td>
                    <td>{{ item.operator }}</td>
                    <td><span class="status-tag">{{ historyActionLabel(item.action) }}</span></td>
                    <td>{{ statusText(item.before_value) }} → {{ statusText(item.after_value) }}</td>
                    <td>{{ item.reason || '-' }}</td>
                  </tr>
                  <tr v-if="!publishHistory.length"><td colspan="5" class="table-empty">暂无发布历史记录</td></tr>
                </tbody>
              </table>
              <div v-if="publishHistory.length > historyPageSize" class="table-pagination-row">
                <el-pagination
                  background
                  layout="prev, pager, next, jumper"
                  :current-page="historyPage"
                  :page-size="historyPageSize"
                  :total="publishHistory.length"
                  @current-change="handleHistoryPageChange"
                />
              </div>
            </div>
          </template>

          <template v-else>
            <div class="admin-page-head">
              <div><h2>题目管理</h2><p>通过 Excel 模板导入或单条维护论文题目，发布后学生即可查看</p></div>
              <div class="admin-actions">
                <button class="admin-btn" @click="downloadTemplate"><i class="el-icon-download" />下载模板</button>
                <button class="admin-btn" @click="triggerImport"><i class="el-icon-upload2" />导入题目</button>
                <button class="admin-btn danger" :disabled="!topics.length" @click="removeAllTopics"><i class="el-icon-delete" />一键删除</button>
                <button class="admin-btn primary" @click="openTopicDialog()"><i class="el-icon-plus" />新增题目</button>
                <button class="admin-btn" @click="loadTopicsAndProgress"><i class="el-icon-refresh" />刷新</button>
                <input ref="topicFile" class="hidden-file" type="file" accept=".xlsx,.xls,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel,text/csv" @change="importTopics" />
              </div>
            </div>

            <div class="admin-card topic-filter-card">
              <div class="progress-filter-field"><label>关键词</label><el-input v-model="topicFilters.keyword" size="small" clearable placeholder="题目名称 / 指导教师" /></div>
              <div class="progress-filter-field"><label>建议专业</label><el-select v-model="topicFilters.major" size="small" style="width:180px"><el-option label="全部专业" value="all" /><el-option v-for="major in topicMajorOptions" :key="major" :label="major" :value="major" /></el-select></div>
              <div class="progress-filter-field"><label>状态</label><el-select v-model="topicFilters.status" size="small" style="width:160px"><el-option label="全部状态" value="all" /><el-option label="已发布" value="published" /><el-option label="已关闭" value="closed" /></el-select></div>
              <div class="progress-filter-field"><label>排序</label><el-select v-model="topicFilters.sortOrder" size="small" style="width:160px"><el-option label="从上到下" value="desc" /><el-option label="从下到上" value="asc" /></el-select></div>
              <button class="admin-btn primary" @click="loadTopicsAndProgress">查询</button>
            </div>

            <div class="admin-card table-card">
              <div class="table-tools"><div class="left">题目列表</div><div class="right">共 {{ filteredTopics.length }} 条记录</div></div>
              <table class="data-table">
                <thead><tr><th>题目编号</th><th>题目名称</th><th>指导教师</th><th>题型</th><th>建议专业</th><th>已选/容量</th><th>状态</th><th>操作</th></tr></thead>
                <tbody>
                  <tr v-for="topic in pagedTopics" :key="topic.id">
                    <td>{{ topic.topic_no }}</td>
                    <td><span class="cell-title">{{ topic.title }}</span></td>
                    <td>{{ topic.teacher_name }}</td>
                    <td>{{ topicTypeLabel(topic) }}</td>
                    <td><span v-for="major in topicMajorTags(topic)" :key="`${topic.id}-${major}`" class="status-tag major-tag">{{ major }}</span></td>
                    <td>{{ topic.selected_count }}/{{ topic.capacity }}</td>
                    <td><span class="progress-status" :class="topic.status === 'published' ? 'selected' : 'unselected'">{{ topicStatusLabel(topic.status) }}</span></td>
                    <td class="table-actions">
                      <button class="table-link-btn" @click="viewTopic(topic)">查看</button>
                      <button class="table-link-btn" @click="openTopicDialog(topic)">编辑</button>
                      <button v-if="topic.status === 'published'" class="table-link-btn" @click="closeTopic(topic)">关闭</button>
                      <button class="table-link-btn danger" @click="removeTopic(topic)">删除</button>
                    </td>
                  </tr>
                  <tr v-if="!filteredTopics.length"><td colspan="8" class="table-empty">暂无匹配的题目</td></tr>
                </tbody>
              </table>
              <div v-if="filteredTopics.length > topicPageSize" class="topic-pagination-row">
                <el-pagination
                  class="topic-pagination"
                  background
                  layout="prev, pager, next, jumper"
                  :current-page="topicPage"
                  :page-size="topicPageSize"
                  :total="filteredTopics.length"
                  @current-change="handleTopicPageChange"
                />
              </div>
            </div>
          </template>
        </section>
        <el-dialog :title="topicDialogMode === 'create' ? '新增题目' : '编辑题目'" :visible.sync="topicDialogVisible" width="560px">
          <div class="form-grid topic-dialog-grid">
            <div class="form-item"><label class="form-label">题目编号</label><el-input v-model="topicForm.topic_no" size="small" /></div>
            <div class="form-item"><label class="form-label">指导教师</label><el-input v-model="topicForm.teacher_name" size="small" /></div>
            <div class="form-item full"><label class="form-label">题目名称</label><el-input v-model="topicForm.title" size="small" /></div>
            <div class="form-item"><label class="form-label">题型</label><el-select v-model="topicForm.topic_type" size="small" style="width:100%"><el-option label="固定题" value="固定题" /><el-option label="自拟题" value="自拟题" /></el-select></div>
            <div class="form-item"><label class="form-label">建议专业</label><el-select v-model="topicForm.major_name" size="small" style="width:100%" @change="syncTopicMajorCode"><el-option v-for="major in majorSelectOptions" :key="major.name" :label="major.name" :value="major.name" /></el-select></div>
            <div class="form-item"><label class="form-label">容量</label><el-input-number v-model="topicForm.capacity" :min="1" :max="99" size="small" /></div>
            <div class="form-item full"><label class="form-label">题目简介</label><el-input v-model="topicForm.intro" type="textarea" :rows="3" size="small" /></div>
          </div>
          <span slot="footer" class="dialog-footer"><button class="admin-btn" @click="topicDialogVisible = false">取消</button><button class="admin-btn primary" @click="saveTopic">保存</button></span>
        </el-dialog>
      </main>
    </div>
  </div>
</template>

<script>
import {
  createActivity,
  createTopic,
  deleteAllTopics,
  deleteTopic,
  endActivity,
  fetchActivities,
  fetchActivityProgress,
  fetchActivityHistory,
  importTopics as importTopicFile,
  fetchTopics,
  pauseActivity,
  publishActivity,
  resumeActivity,
  updateActivity,
  updateTopic
} from '../../api/admin';

export default {
  name: 'AdminHome',
  data() {
    const now = new Date();
    return {
      loading: false,
      activePage: this.$route.query.page === 'topics' ? 'topics' : 'publish',
      activities: [],
      topics: [],
      publishHistory: [],
      progress: null,
      topicDialogVisible: false,
      topicDialogMode: 'create',
      editingTopicId: null,
      majorSelectOptions: [
        { name: '网络安全与执法', code: '网络安全与执法' },
        { name: '信息安全', code: '信息安全' },
        { name: '数据科学与大数据技术', code: '数据科学与大数据技术' },
        { name: '信息安全+数据科学与大数据技术', code: '信息安全+数据科学与大数据技术' },
        { name: '不限专业', code: 'ALL' }
      ],
      topicFilters: {
        keyword: '',
        major: 'all',
        status: 'all',
        sortOrder: 'desc'
      },
      topicPage: 1,
      topicPageSize: 11,
      historyPage: 1,
      historyPageSize: 8,
      activityForm: {
        code: `ACT-${now.getFullYear()}`,
        name: `${now.getFullYear()}届毕业论文选题`,
        grade: String(now.getFullYear()),
        status: 'draft',
        open_at: now,
        close_at: new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000),
        lock_minutes: 5,
        description: '轻量锁题与持续发布管理'
      },
      topicForm: {
        topic_no: `T${now.getFullYear()}001`,
        title: '',
        teacher_name: '',
        teacher_department: '计算机学院',
        topic_type: '固定题',
        major_code: 'ALL',
        major_name: '不限专业',
        capacity: 1,
        intro: '',
        requirements: '',
        status: 'published'
      }
    };
  },
  created() {
    this.loadAll();
  },
  watch: {
    '$route.query.page'(page) {
      this.activePage = page === 'topics' ? 'topics' : 'publish';
    },
    topicFilters: {
      deep: true,
      handler() {
        this.topicPage = 1;
      }
    },
    filteredTopics(topics) {
      const maxPage = Math.max(Math.ceil(topics.length / this.topicPageSize), 1);
      if (this.topicPage > maxPage) {
        this.topicPage = maxPage;
      }
    },
    publishHistory(history) {
      const maxPage = Math.max(Math.ceil(history.length / this.historyPageSize), 1);
      if (this.historyPage > maxPage) {
        this.historyPage = maxPage;
      }
    }
  },
  computed: {
    currentActivityId() {
      return this.activities.length ? this.activities[0].id : null;
    },
    timeValid() {
      return new Date(this.activityForm.open_at).getTime() < new Date(this.activityForm.close_at).getTime();
    },
    statusLabel() {
      const labels = { draft: '未发布', published: '进行中', paused: '已暂停', ended: '已结束' };
      return labels[this.activityForm.status] || this.activityForm.status;
    },
    statusDescription() {
      if (this.activityForm.status === 'draft') return '保存配置后可发布，发布不是一次性终点';
      if (this.activityForm.status === 'paused') return '学生端暂时不能锁题，可随时重新发布恢复';
      if (this.activityForm.status === 'ended') return '当前活动已结束，如需继续开放可重新发布';
      return '配置变更保存后即时生效，可暂停或结束活动';
    },
    publishButtonText() {
      return this.activityForm.status === 'draft' ? '发布选题' : '重新发布';
    },
    filteredTopics() {
      const keyword = this.topicFilters.keyword.trim().toLowerCase();
      const topics = this.topics.filter(topic => {
        const text = `${topic.title || ''}${topic.teacher_name || ''}${topic.topic_no || ''}`.toLowerCase();
        return (!keyword || text.includes(keyword))
          && (this.topicFilters.major === 'all' || this.topicMajorTags(topic).includes(this.topicFilters.major))
          && (this.topicFilters.status === 'all' || topic.status === this.topicFilters.status);
      });
      const direction = this.topicFilters.sortOrder === 'asc' ? 1 : -1;
      return topics.sort((a, b) => direction * this.compareTopicNo(a, b));
    },
    pagedTopics() {
      const start = (this.topicPage - 1) * this.topicPageSize;
      return this.filteredTopics.slice(start, start + this.topicPageSize);
    },
    pagedPublishHistory() {
      const start = (this.historyPage - 1) * this.historyPageSize;
      return this.publishHistory.slice(start, start + this.historyPageSize);
    },
    topicMajorOptions() {
      return [...new Set(this.topics.flatMap(topic => this.topicMajorTags(topic)))];
    }
  },
  methods: {
    formatDate(value) {
      if (!value) return '-';
      const date = new Date(value);
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      const hours = String(date.getHours()).padStart(2, '0');
      const minutes = String(date.getMinutes()).padStart(2, '0');
      const seconds = String(date.getSeconds()).padStart(2, '0');
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
    },
    statusText(status) {
      return { draft: '未发布', published: '进行中', paused: '已暂停', ended: '已结束' }[status] || status || '-';
    },
    handleHistoryPageChange(page) {
      this.historyPage = page;
    },
    historyActionLabel(action) {
      return { publish_activity: '发布', paused_activity: '暂停', ended_activity: '结束' }[action] || action;
    },
    topicStatusLabel(status) {
      return { published: '已发布', closed: '已关闭' }[status] || status;
    },
    isCustomTopic(topic) {
      return Boolean(topic && (`${topic.topic_type}${topic.title}`.includes('自拟')));
    },
    topicTypeLabel(topic) {
      return this.isCustomTopic(topic) ? '自拟题' : '固定题';
    },
    topicMajorTags(topic) {
      const majorName = topic && topic.major_name ? topic.major_name : '不限专业';
      return [...new Set(String(majorName)
        .split(/[+、，,；;/\s]+/)
        .map(item => this.normalizeMajorName(item))
        .filter(Boolean))];
    },
    compareTopicNo(a, b) {
      const left = String(a.topic_no || '');
      const right = String(b.topic_no || '');
      const leftNumber = this.extractTopicNoNumber(left);
      const rightNumber = this.extractTopicNoNumber(right);
      if (Number.isFinite(leftNumber) && Number.isFinite(rightNumber) && leftNumber !== rightNumber) {
        return leftNumber - rightNumber;
      }
      return left.localeCompare(right, 'zh-CN', { numeric: true, sensitivity: 'base' });
    },
    extractTopicNoNumber(value) {
      const matches = String(value).match(/\d+/g);
      return matches ? Number(matches[matches.length - 1]) : NaN;
    },
    handleTopicPageChange(page) {
      this.topicPage = page;
    },
    switchAdminPage(page) {
      this.activePage = page;
      const query = page === 'topics' ? { page: 'topics' } : {};
      if (this.$route.query.page !== query.page) {
        this.$router.replace({ name: 'admin-home', query }).catch(() => {});
      }
      if (page === 'topics') {
        this.loadTopicsAndProgress();
      }
    },
    normalizeActivity(activity) {
      return {
        ...activity,
        open_at: activity.open_at ? new Date(activity.open_at) : null,
        close_at: activity.close_at ? new Date(activity.close_at) : null
      };
    },
    formatLocalDateTime(value) {
      const date = new Date(value);
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      const hours = String(date.getHours()).padStart(2, '0');
      const minutes = String(date.getMinutes()).padStart(2, '0');
      const seconds = String(date.getSeconds()).padStart(2, '0');
      return `${year}-${month}-${day}T${hours}:${minutes}:${seconds}`;
    },
    async loadAll() {
      this.loading = true;
      try {
        this.activities = await fetchActivities();
        if (this.activities.length) {
          const current = this.normalizeActivity(this.activities[0]);
          this.activityForm = { ...this.activityForm, ...current };
        }
        await Promise.all([this.loadTopicsAndProgress(), this.loadPublishHistory()]);
      } catch (error) {
        this.$message.error(error.message);
      } finally {
        this.loading = false;
      }
    },
    async loadTopicsAndProgress() {
      const activity = this.activities[0];
      if (!activity) return;
      const [topics, progress] = await Promise.all([fetchTopics(activity.id), fetchActivityProgress(activity.id)]);
      this.topics = topics;
      this.progress = progress;
    },
    async loadPublishHistory() {
      const activity = this.activities[0];
      this.publishHistory = activity ? await fetchActivityHistory(activity.id) : [];
    },
    async saveActivity() {
      try {
        const payload = { ...this.activityForm, open_at: this.formatLocalDateTime(this.activityForm.open_at), close_at: this.formatLocalDateTime(this.activityForm.close_at) };
        const activity = this.currentActivityId ? await updateActivity(this.currentActivityId, payload) : await createActivity(payload);
        const normalizedActivity = this.normalizeActivity(activity);
        this.activities = [normalizedActivity];
        this.activityForm = { ...this.activityForm, ...normalizedActivity };
        await this.loadTopicsAndProgress();
        await this.loadPublishHistory();
        this.$message.success('设置已保存，发布需单独确认');
      } catch (error) {
        this.$message.error(error.message);
      }
    },
    async confirmPublish() {
      if (!this.currentActivityId) {
        await this.saveActivity();
      }
      if (!this.currentActivityId) return;
      try {
        await this.$confirm('发布后学生端将按开放时间进入可锁题状态，后端会强制校验截止时间。确认发布？', '确认发布选题', { type: 'warning' });
        const activity = await publishActivity(this.currentActivityId, '管理员确认发布');
        const normalizedActivity = this.normalizeActivity(activity);
        this.activities = [normalizedActivity];
        this.activityForm = { ...this.activityForm, ...normalizedActivity };
        await this.loadTopicsAndProgress();
        await this.loadPublishHistory();
        this.$message.success('选题已发布');
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '已取消发布');
      }
    },
    async pauseCurrentActivity() {
      await this.changeStatus(pauseActivity, '暂停后会释放当前所有临时锁定，确认暂停？', '选题已暂停');
    },
    async resumeCurrentActivity() {
      await this.changeStatus(resumeActivity, '恢复后学生可在开放时间内继续锁题，确认恢复？', '选题已恢复');
    },
    async endCurrentActivity() {
      await this.changeStatus(endActivity, '结束后学生不能再锁题或确认，当前临时锁定会释放，确认结束？', '选题已结束');
    },
    async changeStatus(action, message, successText) {
      if (!this.currentActivityId) return;
      try {
        await this.$confirm(message, '状态变更确认', { type: 'warning' });
        const activity = await action(this.currentActivityId, successText);
        const normalizedActivity = this.normalizeActivity(activity);
        this.activities = [normalizedActivity];
        this.activityForm = { ...this.activityForm, ...normalizedActivity };
        await this.loadTopicsAndProgress();
        await this.loadPublishHistory();
        this.$message.success(successText);
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '操作已取消');
      }
    },
    async saveTopic() {
      if (!this.activities.length) {
        this.$message.warning('请先保存活动');
        return;
      }
      try {
        this.syncTopicMajorCode();
        const payload = this.buildTopicPayload();
        if (!payload) return;
        if (this.topicDialogMode === 'edit' && this.editingTopicId) {
          await updateTopic(this.editingTopicId, payload);
        } else {
          await createTopic(payload);
        }
        await this.loadTopicsAndProgress();
        this.topicDialogVisible = false;
        this.$message.success(this.topicDialogMode === 'edit' ? '题目已保存' : '题目已新增');
      } catch (error) {
        this.$message.error(error.message);
      }
    },
    buildTopicPayload() {
      const capacity = Number(this.topicForm.capacity);
      const payload = {
        ...this.topicForm,
        activity_id: this.activities[0].id,
        topic_no: String(this.topicForm.topic_no || '').trim(),
        title: String(this.topicForm.title || '').trim(),
        teacher_name: String(this.topicForm.teacher_name || '').trim(),
        teacher_department: String(this.topicForm.teacher_department || '计算机学院').trim(),
        topic_type: this.topicForm.topic_type === '自拟题' ? '自拟题' : '固定题',
        major_code: String(this.topicForm.major_code || 'ALL').trim(),
        major_name: String(this.topicForm.major_name || '不限专业').trim(),
        capacity,
        intro: String(this.topicForm.intro || '').trim(),
        requirements: String(this.topicForm.requirements || '').trim(),
        status: this.topicForm.status || 'published'
      };
      if (!payload.topic_no) {
        this.$message.warning('请填写题目编号');
        return null;
      }
      if (!payload.title) {
        this.$message.warning('请填写题目名称');
        return null;
      }
      if (!Number.isInteger(capacity) || capacity < 1 || capacity > 99) {
        this.$message.warning('容量必须是 1 到 99 的整数');
        return null;
      }
      return payload;
    },
    resetTopicForm() {
      const now = new Date();
      this.topicForm = {
        topic_no: `T${now.getFullYear()}001`,
        title: '',
        teacher_name: '',
        teacher_department: '计算机学院',
        topic_type: '固定题',
        major_code: 'ALL',
        major_name: '不限专业',
        capacity: 1,
        intro: '',
        requirements: '',
        status: 'published'
      };
    },
    syncTopicMajorCode() {
      this.topicForm.major_name = this.normalizeMajorName(this.topicForm.major_name);
      const major = this.majorSelectOptions.find(item => item.name === this.topicForm.major_name);
      this.topicForm.major_code = major ? major.code : this.topicForm.major_name || 'ALL';
    },
    normalizeMajorName(value) {
      const name = String(value || '').trim();
      const names = {
        大数据: '数据科学与大数据技术',
        大数据专业: '数据科学与大数据技术',
        数据科学与大数据专业: '数据科学与大数据技术',
        '信安+大数据': '信息安全+数据科学与大数据技术'
      };
      return names[name] || name || '不限专业';
    },
    openTopicDialog(topic) {
      this.topicDialogMode = topic ? 'edit' : 'create';
      this.editingTopicId = topic ? topic.id : null;
      if (topic) {
        this.topicForm = { ...topic, topic_type: this.topicTypeLabel(topic) };
      } else {
        this.resetTopicForm();
      }
      this.topicDialogVisible = true;
    },
    viewTopic(topic) {
      const intro = this.escapeHtml(topic.intro || '暂无简介').replace(/\r?\n/g, '<br>');
      const content = [
        `指导教师：${this.escapeHtml(topic.teacher_name || '-')}`,
        `建议专业：${this.escapeHtml(this.topicMajorTags(topic).join('、') || '-')}`,
        `容量：${this.escapeHtml(topic.capacity)}`,
        '',
        intro
      ].join('<br>');
      this.$alert(content, topic.title, { dangerouslyUseHTMLString: true });
    },
    async closeTopic(topic) {
      try {
        await this.$confirm('关闭后学生端将不再展示该题目，确认关闭？', '关闭题目', { type: 'warning' });
        await updateTopic(topic.id, { ...topic, status: 'closed' });
        await this.loadTopicsAndProgress();
        this.$message.success('题目已关闭');
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '操作已取消');
      }
    },
    async removeTopic(topic) {
      if (topic.selected_count > 0 || topic.locked_count > 0) {
        this.$message.warning('已有学生选择或临时锁定的题目不能删除，请先关闭或处理占用');
        return;
      }
      try {
        await this.$confirm(`删除后不可恢复，确认删除题目“${topic.title}”？`, '删除题目', { type: 'warning' });
        await deleteTopic(topic.id);
        await this.loadTopicsAndProgress();
        this.$message.success('题目已删除');
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '操作已取消');
      }
    },
    async removeAllTopics() {
      if (!this.currentActivityId || !this.topics.length) return;
      const occupied = this.topics.some(topic => topic.selected_count > 0 || topic.locked_count > 0);
      if (occupied) {
        this.$message.warning('已有学生选择或临时锁定的题目不能一键删除，请先处理占用');
        return;
      }
      try {
        await this.$confirm(`将删除当前活动的全部 ${this.topics.length} 个题目，删除后不可恢复。确认继续？`, '一键删除题目', { type: 'warning' });
        const result = await deleteAllTopics(this.currentActivityId);
        await this.loadTopicsAndProgress();
        this.$message.success(`已删除 ${result.deleted_count || 0} 个题目`);
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '操作已取消');
      }
    },
    downloadTemplate() {
      const rows = [
        ['2026届本科毕业论文（设计）选题', '', '', '', ''],
        ['序号', '指导教师', '联系电话', '论文（设计）选题', '建议学生专业'],
        ['1', '张明', '13800000000', '面向校园网络的异常流量检测与可视化分析', '信安']
      ];
      const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="UTF-8"><style>td{mso-number-format:'\\@';}</style></head><body><table>${rows.map(row => `<tr>${row.map(value => `<td>${this.escapeHtml(value)}</td>`).join('')}</tr>`).join('')}</table></body></html>`;
      const blob = new Blob([html], { type: 'application/vnd.ms-excel;charset=utf-8;' });
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = '题目导入模板.xls';
      link.click();
      URL.revokeObjectURL(link.href);
    },
    triggerImport() {
      this.$refs.topicFile.click();
    },
    async importTopics(event) {
      const file = event.target.files[0];
      event.target.value = '';
      if (!file || !this.activities.length) return;
      try {
        const result = await importTopicFile(this.activities[0].id, file);
        await this.loadTopicsAndProgress();
        const skipped = result.skipped_count ? `，跳过 ${result.skipped_count} 个重复题目` : '';
        this.$message.success(`已导入 ${result.imported_count} 个题目${skipped}`);
      } catch (error) {
        this.$message.error(error.message || '导入失败，请检查模板内容');
      }
    },
    escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
    },
    logoutAndGo() {
      this.$store.dispatch('logout');
      this.$router.replace({ name: 'login' });
    }
  }
};
</script>

