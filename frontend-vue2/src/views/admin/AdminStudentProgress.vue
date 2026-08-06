<template>
  <div class="admin-wrap">
    <div class="admin-app">
      <aside class="admin-side">
        <div class="admin-logo"><span class="logo-mark">论</span><span>毕业论文选题管理</span></div>
        <nav class="admin-nav">
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-home' })"><i class="el-icon-setting" />选题发布</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-home', query: { page: 'topics' } })"><i class="el-icon-tickets" />题目管理</button>
          <button class="admin-nav-item active"><i class="el-icon-user" />学生进度</button>
          <button class="admin-nav-item" @click="$router.push({ name: 'admin-results' })"><i class="el-icon-data-analysis" />选题结果</button>
        </nav>
        <div class="admin-side-bottom">轻量直接选题模式<br>发布活动 → 导入题目 → 学生选题 → 导出结果</div>
      </aside>

      <main v-loading="loading" class="admin-main">
        <header class="admin-top">
          <div class="breadcrumb"><span>教学管理</span><span>/</span><b>学生进度</b></div>
          <div class="admin-user"><span>网络空间安全学院管理员</span><div class="admin-avatar">管</div><button class="admin-logout" @click="logoutAndGo">退出</button></div>
        </header>

        <section class="admin-content">
          <div class="admin-page-head">
            <div><h2>学生选题进度</h2><p>查看当前活动下每位学生的选题状态和临时锁定情况</p></div>
            <div class="admin-actions"><button class="admin-btn" @click="loadData"><i class="el-icon-refresh" />刷新</button></div>
          </div>

          <div class="admin-kpis progress-kpis">
            <div class="admin-card kpi"><div class="kpi-top">参与学生<span class="kpi-icon"><i class="el-icon-user" /></span></div><div class="kpi-value">{{ progressRows.length }}</div><div class="kpi-foot">当前活动名单</div></div>
            <div class="admin-card kpi"><div class="kpi-top">已确认<span class="kpi-icon"><i class="el-icon-check" /></span></div><div class="kpi-value">{{ selectedCount }}</div><div class="kpi-foot">已形成正式结果</div></div>
            <div class="admin-card kpi"><div class="kpi-top">临时锁定<span class="kpi-icon"><i class="el-icon-time" /></span></div><div class="kpi-value">{{ lockedCount }}</div><div class="kpi-foot">等待学生最终确认</div></div>
            <div class="admin-card kpi"><div class="kpi-top">未选题<span class="kpi-icon"><i class="el-icon-warning-outline" /></span></div><div class="kpi-value">{{ unselectedCount }}</div><div class="kpi-foot">可继续提醒</div></div>
          </div>

          <div class="admin-card progress-filter-card">
            <div class="progress-filter-field"><label>关键词</label><el-input v-model="keyword" size="small" clearable placeholder="学号 / 姓名 / 题目" /></div>
            <div class="progress-filter-field"><label>年级</label><el-select v-model="gradeFilter" size="small" style="width:140px"><el-option label="全部年级" value="all" /><el-option v-for="grade in gradeOptions" :key="grade" :label="grade" :value="grade" /></el-select></div>
            <div class="progress-filter-field"><label>专业</label><el-select v-model="majorFilter" size="small" style="width:180px"><el-option label="全部专业" value="all" /><el-option v-for="major in majorOptions" :key="major" :label="major" :value="major" /></el-select></div>
            <div class="progress-filter-field"><label>区队</label><el-select v-model="squadFilter" size="small" style="width:140px"><el-option label="全部区队" value="all" /><el-option v-for="squad in squadOptions" :key="squad" :label="squad" :value="squad" /></el-select></div>
            <div class="progress-filter-field"><label>状态</label><el-select v-model="statusFilter" size="small" style="width:160px"><el-option label="全部状态" value="all" /><el-option label="已确认" value="selected" /><el-option label="临时锁定" value="locked" /><el-option label="未选题" value="unselected" /></el-select></div>
            <div class="progress-filter-summary">显示 {{ filteredRows.length }} / {{ progressRows.length }} 人</div>
          </div>

          <div class="admin-card table-card">
            <div class="table-tools"><div class="left">学生选题进度</div><div class="right">状态由后端实时汇总</div></div>
            <table class="data-table progress-table">
              <thead><tr><th>学号</th><th>姓名</th><th>年级</th><th>专业</th><th>区队</th><th>状态</th><th>题目</th><th>指导教师</th><th>锁定剩余</th><th>确认时间</th></tr></thead>
              <tbody>
                <tr v-for="item in pagedRows" :key="item.student_id">
                  <td>{{ item.student_no }}</td>
                  <td><span class="cell-title">{{ item.student_name }}</span></td>
                  <td>{{ item.grade || '-' }}</td>
                  <td>{{ item.major_name }}</td>
                  <td>{{ item.squad || '-' }}</td>
                  <td><span class="progress-status" :class="item.status">{{ statusLabel(item.status) }}</span></td>
                  <td>{{ item.topic_title || '-' }}</td>
                  <td>{{ item.teacher_name || '-' }}</td>
                  <td>{{ item.status === 'locked' ? `${item.reservation_remaining_seconds}s` : '-' }}</td>
                  <td>{{ item.confirmed_at ? formatDate(item.confirmed_at) : '-' }}</td>
                </tr>
                <tr v-if="!filteredRows.length"><td colspan="10" class="table-empty">暂无匹配的学生进度</td></tr>
              </tbody>
            </table>
            <div v-if="filteredRows.length > progressPageSize" class="table-pagination-row">
              <el-pagination
                background
                layout="prev, pager, next, jumper"
                :current-page="progressPage"
                :page-size="progressPageSize"
                :total="filteredRows.length"
                @current-change="handleProgressPageChange"
              />
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>
</template>

<script>
import { fetchActivities, fetchStudentProgress } from '../../api/admin';

export default {
  name: 'AdminStudentProgress',
  data() {
    return {
      loading: false,
      progressRows: [],
      keyword: '',
      gradeFilter: 'all',
      majorFilter: 'all',
      squadFilter: 'all',
      statusFilter: 'all',
      progressPage: 1,
      progressPageSize: 10
    };
  },
  computed: {
    filteredRows() {
      const keyword = this.keyword.trim().toLowerCase();
      return this.progressRows.filter(item => {
        const text = `${item.student_no}${item.student_name}${item.grade || ''}${item.major_name || ''}${item.squad || ''}${item.topic_title || ''}${item.teacher_name || ''}`.toLowerCase();
        return (!keyword || text.includes(keyword))
          && (this.gradeFilter === 'all' || item.grade === this.gradeFilter)
          && (this.majorFilter === 'all' || item.major_name === this.majorFilter)
          && (this.squadFilter === 'all' || item.squad === this.squadFilter)
          && (this.statusFilter === 'all' || item.status === this.statusFilter);
      });
    },
    pagedRows() {
      const start = (this.progressPage - 1) * this.progressPageSize;
      return this.filteredRows.slice(start, start + this.progressPageSize);
    },
    gradeOptions() {
      return this.uniqueValues('grade');
    },
    majorOptions() {
      return this.uniqueValues('major_name');
    },
    squadOptions() {
      return this.uniqueValues('squad');
    },
    selectedCount() {
      return this.progressRows.filter(item => item.status === 'selected').length;
    },
    lockedCount() {
      return this.progressRows.filter(item => item.status === 'locked').length;
    },
    unselectedCount() {
      return this.progressRows.filter(item => item.status === 'unselected').length;
    }
  },
  created() {
    this.loadData();
  },
  watch: {
    keyword() {
      this.resetProgressPage();
    },
    gradeFilter() {
      this.resetProgressPage();
    },
    majorFilter() {
      this.resetProgressPage();
    },
    squadFilter() {
      this.resetProgressPage();
    },
    statusFilter() {
      this.resetProgressPage();
    },
    filteredRows(rows) {
      const maxPage = Math.max(Math.ceil(rows.length / this.progressPageSize), 1);
      if (this.progressPage > maxPage) {
        this.progressPage = maxPage;
      }
    }
  },
  methods: {
    resetProgressPage() {
      this.progressPage = 1;
    },
    handleProgressPageChange(page) {
      this.progressPage = page;
    },
    uniqueValues(key) {
      return [...new Set(this.progressRows.map(item => item[key]).filter(Boolean))];
    },
    async loadData() {
      this.loading = true;
      try {
        const activities = await fetchActivities();
        if (!activities.length) {
          this.progressRows = [];
          return;
        }
        this.progressRows = await fetchStudentProgress(activities[0].id);
      } catch (error) {
        this.$message.error(error.message);
      } finally {
        this.loading = false;
      }
    },
    statusLabel(status) {
      return { selected: '已确认', locked: '临时锁定', unselected: '未选题' }[status] || status;
    },
    formatDate(value) {
      return new Date(value).toLocaleString('zh-CN', { hour12: false }).replace(/\//g, '-');
    },
    logoutAndGo() {
      this.$store.dispatch('logout');
      this.$router.replace({ name: 'login' });
    }
  }
};
</script>
