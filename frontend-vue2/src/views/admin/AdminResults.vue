<template>
  <div class="admin-wrap">
    <div class="admin-app">
      <aside class="admin-side">
        <div class="admin-logo"><span class="logo-mark">论</span><span>毕业论文选题管理</span></div>
        <nav class="admin-nav">
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-home' })"><i class="el-icon-setting" />选题发布</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-home', query: { page: 'topics' } })"><i class="el-icon-tickets" />题目管理</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-student-progress' })"><i class="el-icon-user" />学生进度</button>
          <button class="admin-nav-item active"><i class="el-icon-data-analysis" />选题结果</button>
        </nav>
        <div class="admin-side-bottom">轻量直接选题模式<br>发布活动 → 导入题目 → 学生选题 → 导出结果</div>
      </aside>

      <main v-loading="loading" class="admin-main">
        <header class="admin-top">
          <div class="breadcrumb"><span>教学管理</span><span>/</span><b>选题结果</b></div>
          <div class="admin-user"><span>网络空间安全学院管理员</span><div class="admin-avatar">管</div><button class="admin-logout" @click="logoutAndGo">退出</button></div>
        </header>

        <section class="admin-content">
          <div class="admin-page-head">
            <div><h2>选题结果</h2><p>查看最终选题数据并导出结果或未选学生名单</p></div>
            <div class="admin-actions">
              <button class="admin-btn" title="导出全部题目及已选学生信息" @click="exportAllTopics"><i class="el-icon-download" />导出全部选题</button>
              <button class="admin-btn" title="导出当前筛选条件下的未选学生" @click="exportUnselected"><i class="el-icon-download" />导出当前筛选未选学生</button>
              <button class="admin-btn primary" title="导出当前筛选条件下的选题结果" @click="exportResults"><i class="el-icon-download" />导出当前筛选选题结果</button>
            </div>
          </div>

          <div class="admin-kpis results-kpis">
            <div class="admin-card kpi"><div class="kpi-top">已选学生<span class="kpi-icon"><i class="el-icon-check" /></span></div><div class="kpi-value">{{ selections.length }}</div><div class="kpi-foot">最终结果记录</div></div>
            <div class="admin-card kpi"><div class="kpi-top">未选学生<span class="kpi-icon"><i class="el-icon-warning-outline" /></span></div><div class="kpi-value">-</div><div class="kpi-foot">当前接口未提供完整名单</div></div>
            <div class="admin-card kpi"><div class="kpi-top">选题完成率<span class="kpi-icon"><i class="el-icon-data-analysis" /></span></div><div class="kpi-value">-</div><div class="kpi-foot">按当前参与名单</div></div>
            <div class="admin-card kpi"><div class="kpi-top">已满题目<span class="kpi-icon"><i class="el-icon-tickets" /></span></div><div class="kpi-value">{{ fullTopicCount }}</div><div class="kpi-foot">容量已用完</div></div>
          </div>

          <div class="admin-card progress-filter-card">
            <div class="progress-filter-field"><label>年级</label><el-select v-model="exportFilters.grade" size="small" style="width:140px"><el-option label="全部年级" value="all" /><el-option v-for="grade in gradeOptions" :key="grade" :label="grade" :value="grade" /></el-select></div>
            <div class="progress-filter-field"><label>专业</label><el-select v-model="exportFilters.major" size="small" style="width:180px"><el-option label="全部专业" value="all" /><el-option v-for="major in majorOptions" :key="major" :label="major" :value="major" /></el-select></div>
            <div class="progress-filter-field"><label>区队</label><el-select v-model="exportFilters.squad" size="small" style="width:140px"><el-option label="全部区队" value="all" /><el-option v-for="squad in squadOptions" :key="squad" :label="squad" :value="squad" /></el-select></div>
            <div class="progress-filter-field"><label>指导老师</label><el-select v-model="exportFilters.teacher" size="small" style="width:160px"><el-option label="全部老师" value="all" /><el-option v-for="teacher in teacherOptions" :key="teacher" :label="teacher" :value="teacher" /></el-select></div>
            <button class="admin-btn" @click="resetExportFilters">重置</button>
            <div class="progress-filter-summary">显示 {{ filteredSelections.length }} / {{ selections.length }} 条</div>
            <div class="export-filter-hint"><i class="el-icon-info" /> 筛选后请点击右上角对应的“导出当前筛选”按钮；年级、专业、区队适用于两种导出，指导老师仅适用于选题结果导出。</div>
          </div>

          <div class="admin-card table-card">
            <div class="table-tools"><div class="left">最终选题结果</div><div class="right">共 {{ filteredSelections.length }} 条记录</div></div>
            <table class="data-table">
              <thead><tr><th>学号</th><th>姓名</th><th>专业</th><th>题目编号</th><th>题目名称</th><th>指导教师</th><th>选题时间</th><th>操作</th></tr></thead>
              <tbody>
                <tr v-for="item in pagedSelections" :key="item.id">
                  <td>{{ item.student_no }}</td>
                  <td><span class="cell-title">{{ item.student_name }}</span></td>
                  <td>{{ item.major_name }}</td>
                  <td>{{ item.topic_no }}</td>
                  <td><span class="cell-title">{{ item.topic_title }}</span></td>
                  <td>{{ item.teacher_name }}</td>
                  <td>{{ formatDate(item.confirmed_at) }}</td>
                  <td><button class="table-link-btn" @click="cancelResult(item)">取消选题</button></td>
                </tr>
                <tr v-if="!filteredSelections.length"><td colspan="8" class="table-empty">暂无符合筛选条件的选题结果</td></tr>
              </tbody>
            </table>
            <div v-if="filteredSelections.length > resultsPageSize" class="table-pagination-row">
              <el-pagination
                background
                layout="prev, pager, next, jumper"
                :current-page="resultsPage"
                :page-size="resultsPageSize"
                :total="filteredSelections.length"
                @current-change="handleResultsPageChange"
              />
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>
</template>

<script>
import { cancelSelection, fetchActivities, fetchSelections, fetchStudentProgress, fetchTopics } from '../../api/admin';
import { downloadXlsx } from '../../utils/xlsx';

export default {
  name: 'AdminResults',
  data() {
    return {
      loading: false,
      currentActivity: null,
      selections: [],
      topics: [],
      progressRows: [],
      exportFilters: {
        grade: 'all',
        major: 'all',
        squad: 'all',
        teacher: 'all'
      },
      resultsPage: 1,
      resultsPageSize: 10
    };
  },
  computed: {
    progressBySelectionId() {
      return new Map(this.progressRows.filter(row => row.selection_id).map(row => [row.selection_id, row]));
    },
    progressByStudentNo() {
      return new Map(this.progressRows.map(row => [String(row.student_no), row]));
    },
    enrichedSelections() {
      return this.selections.map(selection => {
        const progress = this.progressBySelectionId.get(selection.id) || this.progressByStudentNo.get(String(selection.student_no)) || {};
        return {
          ...selection,
          grade: progress.grade || '',
          squad: progress.squad || selection.squad || ''
        };
      });
    },
    filteredSelections() {
      return this.enrichedSelections.filter(item => this.matchesExportFilters(item));
    },
    pagedSelections() {
      const start = (this.resultsPage - 1) * this.resultsPageSize;
      return this.filteredSelections.slice(start, start + this.resultsPageSize);
    },
    filteredUnselectedRows() {
      return this.progressRows.filter(item => item.status === 'unselected' && this.matchesExportFilters(item, true));
    },
    gradeOptions() {
      return this.uniqueValues(this.progressRows, 'grade');
    },
    majorOptions() {
      return this.uniqueValues([...this.progressRows, ...this.selections], 'major_name');
    },
    squadOptions() {
      return this.uniqueValues(this.progressRows, 'squad');
    },
    teacherOptions() {
      return this.uniqueValues(this.selections, 'teacher_name');
    },
    fullTopicCount() {
      return this.topics.filter(topic => topic.remaining <= 0).length;
    },
    selectionRowsByTopicNo() {
      const rows = new Map();
      this.enrichedSelections.forEach(selection => {
        const key = String(selection.topic_no || '');
        if (!rows.has(key)) {
          rows.set(key, []);
        }
        rows.get(key).push(selection);
      });
      return rows;
    }
  },
  created() {
    this.loadData();
  },
  watch: {
    exportFilters: {
      deep: true,
      handler() {
        this.resultsPage = 1;
      }
    },
    filteredSelections(rows) {
      const maxPage = Math.max(Math.ceil(rows.length / this.resultsPageSize), 1);
      if (this.resultsPage > maxPage) {
        this.resultsPage = maxPage;
      }
    }
  },
  methods: {
    uniqueValues(rows, key) {
      return [...new Set(rows.map(item => item[key]).filter(Boolean))];
    },
    matchesExportFilters(item, ignoreTeacher = false) {
      return (this.exportFilters.grade === 'all' || item.grade === this.exportFilters.grade)
        && (this.exportFilters.major === 'all' || item.major_name === this.exportFilters.major)
        && (this.exportFilters.squad === 'all' || item.squad === this.exportFilters.squad)
        && (ignoreTeacher || this.exportFilters.teacher === 'all' || item.teacher_name === this.exportFilters.teacher);
    },
    resetExportFilters() {
      this.exportFilters = { grade: 'all', major: 'all', squad: 'all', teacher: 'all' };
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
    handleResultsPageChange(page) {
      this.resultsPage = page;
    },
    async loadData() {
      this.loading = true;
      try {
        const activities = await fetchActivities();
        this.currentActivity = activities.length ? activities[0] : null;
        const activityId = this.currentActivity ? this.currentActivity.id : null;
        const [selections, topics, progressRows] = await Promise.all([
          fetchSelections(activityId),
          fetchTopics(activityId),
          activityId ? fetchStudentProgress(activityId) : Promise.resolve([])
        ]);
        this.selections = selections;
        this.topics = topics;
        this.progressRows = progressRows;
      } catch (error) {
        this.$message.error(error.message);
      } finally {
        this.loading = false;
      }
    },
    formatDate(value) {
      if (!value) return '-';
      return new Date(value).toLocaleString('zh-CN', { hour12: false }).replace(/\//g, '-');
    },
    download(filename, rows) {
      downloadXlsx(filename, [{ name: '导出结果', rows }]);
    },
    cell(value, style) {
      return { value, style };
    },
    exportResults() {
      if (!this.filteredSelections.length) {
        this.$message.warning('当前筛选条件下没有可导出的选题结果');
        return;
      }
      this.download('毕业论文选题结果.xlsx', [
        ['学号', '姓名', '年级', '专业', '区队', '题目编号', '题目名称', '指导教师', '选题时间'],
        ...this.filteredSelections.map(item => [
          item.student_no,
          item.student_name,
          item.grade,
          item.major_name,
          item.squad,
          item.topic_no,
          item.topic_title,
          item.teacher_name,
          this.formatDate(item.confirmed_at)
        ])
      ]);
      this.$message.success('选题结果已导出');
    },
    exportAllTopics() {
      if (!this.topics.length) {
        this.$message.warning('当前没有可导出的选题');
        return;
      }
      const sortedTopics = [...this.topics].sort(this.compareTopicNo);
      const grade = this.currentActivity && this.currentActivity.grade ? this.currentActivity.grade : new Date().getFullYear();
      const rows = [
        [
          this.cell(`${grade}届本科毕业论文（设计）选题`, 'title'),
          this.cell('', 'title'),
          this.cell('', 'title'),
          this.cell('', 'title'),
          this.cell('', 'title')
        ],
        ['序号', '论文（设计）选题', '建议学生专业', '学生姓名', '区队'].map(value => this.cell(value, 'header')),
        ...sortedTopics.map((topic, index) => {
          const selectedRows = this.selectionRowsByTopicNo.get(String(topic.topic_no || '')) || [];
          return [
            this.cell(index + 1, 'bodyCenter'),
            this.cell(topic.title, 'body'),
            this.cell(topic.major_name, 'bodyCenter'),
            this.cell(selectedRows.map(item => item.student_name).filter(Boolean).join('、'), 'bodyCenter'),
            this.cell(selectedRows.map(item => item.squad).filter(Boolean).join('、'), 'bodyCenter')
          ];
        })
      ];
      downloadXlsx('全部选题及学生信息.xlsx', [{
        name: 'Sheet1',
        rows,
        cols: [6, 85, 23, 15, 10],
        merges: ['A1:E1'],
        rowHeights: { 1: 30, 2: 24 }
      }]);
      this.$message.success(`已导出 ${sortedTopics.length} 个选题`);
    },
    exportUnselected() {
      if (!this.filteredUnselectedRows.length) {
        this.$message.warning('当前筛选条件下没有可导出的未选学生');
        return;
      }
      this.download('未选学生名单.xlsx', [
        ['学号', '姓名', '年级', '专业', '区队'],
        ...this.filteredUnselectedRows.map(item => [
          item.student_no,
          item.student_name,
          item.grade,
          item.major_name,
          item.squad
        ])
      ]);
      this.$message.success(`已导出 ${this.filteredUnselectedRows.length} 条未选学生`);
    },
    async cancelResult(item) {
      try {
        const { value } = await this.$prompt('请输入取消原因', '取消学生选题', {
          inputValue: '学生误选，管理员协助取消',
          inputValidator: text => Boolean(text && text.trim()),
          inputErrorMessage: '必须填写原因'
        });
        await cancelSelection(item.id, value);
        await this.loadData();
        this.$message.success('选题结果已取消，名额已释放');
      } catch (error) {
        if (error !== 'cancel') this.$message.error(error.message || '操作已取消');
      }
    },
    logoutAndGo() {
      this.$store.dispatch('logout');
      this.$router.replace({ name: 'login' });
    }
  }
};
</script>
