<template>
  <div class="stage">
    <div class="phone-wrap">
      <div class="phone">
        <div class="phone-content">
          <header class="mobile-topbar">
            <span class="mobile-title">我的选题</span>
            <button class="mobile-logout" @click="logoutAndGo">退出</button>
          </header>

          <main
            ref="mineScroll"
            v-loading="loading"
            class="mobile-scroll mine-scroll"
            @touchstart="handlePullStart"
            @touchmove="handlePullMove"
            @touchend="handlePullEnd"
            @touchcancel="handlePullCancel"
          >
            <div class="pull-refresh" :class="{ active: pullDistance >= pullThreshold, refreshing: pullingRefresh }" :style="pullRefreshStyle">
              <i class="el-icon-refresh" />
              <span>{{ pullRefreshText }}</span>
            </div>
            <div class="pull-content" :style="pullContentStyle">
            <template v-if="currentSelection">
              <section class="white-card selection-success">
                <div class="success-mark"><i class="el-icon-check" /></div>
                <div class="success-title">选题成功</div>
                <div class="success-sub">结果已保存，刷新或更换设备后仍可查看</div>
              </section>

              <section class="white-card selection-card">
                <div class="status-line">
                  <span>当前选题</span>
                  <span class="green-pill">已选中</span>
                </div>
                <div class="selection-topic">{{ displayTitle }}</div>
                <div class="teacher-row">
                  <div class="avatar">{{ currentSelection.topic.teacher_name.slice(0, 1) }}</div>
                  <div>
                    <strong>{{ currentSelection.topic.teacher_name }}</strong>
                    <small>{{ currentSelection.topic.teacher_department }}</small>
                  </div>
                </div>
                <div class="mine-kv">
                  <div><span>学号</span><b>{{ studentProfile ? studentProfile.student_no : '-' }}</b></div>
                  <div><span>专业</span><b>{{ studentProfile ? studentProfile.major_name : '-' }}</b></div>
                  <div><span>题目编号</span><b>{{ currentSelection.topic.topic_no }}</b></div>
                  <div v-if="currentSelection.custom_title"><span>自拟题目</span><b>{{ currentSelection.custom_title }}</b></div>
                  <div><span>选题时间</span><b>{{ formatDate(currentSelection.confirmed_at) }}</b></div>
                </div>
              </section>

              <section class="white-card info-card">
                <h4>调整说明</h4>
                <p>如需更换题目，可在学生端取消当前选题后重新选择；管理员端也可以协助取消。</p>
              </section>

              <div class="mine-action-grid">
                <button class="mine-action-btn danger" @click="cancelSelection">取消选题</button>
                <button class="mine-action-btn primary" @click="$router.push({ name: 'student-topics' })">返回题目列表</button>
              </div>
            </template>

            <section v-else class="white-card empty-card">
              <div class="empty-icon"><i class="el-icon-tickets" /></div>
              <h3>你还没有完成选题</h3>
              <p>系统已根据你的专业自动匹配可选题目，进入列表即可直接查看和选择。</p>
              <button class="primary-btn full-btn" @click="$router.push({ name: 'student-topics' })">开始选题</button>
            </section>
            </div>
          </main>

          <nav class="mobile-bottom">
            <button class="tab-item" @click="$router.push({ name: 'student-topics' })"><i class="el-icon-tickets" /><span>选题</span></button>
            <button class="tab-item active"><i class="el-icon-user" /><span>我的选题</span></button>
          </nav>

          <div v-if="cancelConfirmOpen" class="confirm-mask" @click.self="cancelConfirmOpen = false">
            <section class="confirm-sheet">
              <div class="sheet-handle" />
              <h3>取消选题</h3>
              <p>取消后将释放当前名额，可重新选择其他题目。</p>
              <div class="confirm-topic">{{ displayTitle }}</div>
              <div class="sheet-actions">
                <button class="ghost-btn" @click="cancelConfirmOpen = false">再看看</button>
                <button class="primary-btn danger-btn" @click="confirmCancelSelection">确认取消</button>
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapActions, mapState } from 'vuex';

export default {
  name: 'StudentMine',
  data() {
    return {
      pullStartY: null,
      pullDistance: 0,
      pullThreshold: 64,
      pullingRefresh: false,
      pullReturning: false,
      pullReturnTimer: null,
      cancelConfirmOpen: false
    };
  },
  computed: {
    ...mapState(['currentSelection', 'studentProfile', 'loading']),
    displayTitle() {
      if (!this.currentSelection) return '';
      return this.currentSelection.custom_title || this.currentSelection.topic.title;
    },
    pullRefreshText() {
      if (this.pullingRefresh) return '正在刷新';
      if (this.pullDistance >= this.pullThreshold) return '松开刷新';
      return '下拉刷新';
    },
    pullRefreshStyle() {
      const translate = this.pullDistance ? Math.min(42, this.pullDistance - 42) : -42;
      return {
        opacity: this.pullDistance || this.pullingRefresh ? 1 : 0,
        transform: `translateY(${translate}px)`
      };
    },
    pullContentStyle() {
      const translate = this.pullingRefresh ? 76 : this.pullDistance;
      return {
        transform: `translateY(${translate}px)`,
        transition: this.pullReturning ? 'transform 360ms cubic-bezier(.18, 1.28, .34, 1)' : 'none'
      };
    }
  },
  created() {
    this.loadStudentMine();
  },
  beforeDestroy() {
    window.clearTimeout(this.pullReturnTimer);
  },
  methods: {
    ...mapActions(['loadStudentMine', 'cancelCurrentSelection']),
    isPullAtTop() {
      return !this.$refs.mineScroll || this.$refs.mineScroll.scrollTop <= 0;
    },
    handlePullStart(event) {
      if (this.pullingRefresh || !this.isPullAtTop()) {
        this.pullStartY = null;
        return;
      }
      window.clearTimeout(this.pullReturnTimer);
      this.pullStartY = event.touches[0].clientY;
      this.pullDistance = 0;
      this.pullReturning = false;
    },
    handlePullMove(event) {
      if (this.pullStartY === null || this.pullingRefresh) return;
      const distance = event.touches[0].clientY - this.pullStartY;
      if (distance <= 0) {
        this.pullDistance = 0;
        return;
      }
      if (!this.isPullAtTop()) {
        this.handlePullCancel();
        return;
      }
      event.preventDefault();
      this.pullDistance = this.elasticPullDistance(distance);
    },
    async handlePullEnd() {
      if (this.pullStartY === null) return;
      const shouldRefresh = this.pullDistance >= this.pullThreshold;
      this.pullStartY = null;
      if (!shouldRefresh) {
        this.animatePullBack();
        return;
      }
      this.pullingRefresh = true;
      this.pullReturning = true;
      this.pullDistance = 76;
      try {
        await this.loadStudentMine();
        this.$message.success('已刷新');
      } catch (error) {
        this.$message.error(error.message);
      } finally {
        this.pullingRefresh = false;
        this.animatePullBack();
      }
    },
    handlePullCancel() {
      this.pullStartY = null;
      this.animatePullBack();
    },
    elasticPullDistance(distance) {
      if (distance <= 96) {
        return distance * 0.58;
      }
      return Math.min(118, 56 + Math.sqrt(distance - 96) * 5.2);
    },
    animatePullBack() {
      window.clearTimeout(this.pullReturnTimer);
      this.pullReturning = true;
      this.pullDistance = 0;
      this.pullReturnTimer = window.setTimeout(() => {
        this.pullReturning = false;
      }, 380);
    },
    formatDate(value) {
      if (!value) return '-';
      return new Date(value).toLocaleString('zh-CN', { hour12: false }).replace(/\//g, '-');
    },
    cancelSelection() {
      this.cancelConfirmOpen = true;
    },
    async confirmCancelSelection() {
      try {
        await this.cancelCurrentSelection('学生自行取消');
        this.cancelConfirmOpen = false;
        this.$message.success('已取消选题，名额已释放');
      } catch (error) {
        this.$message.error(error.message || '操作失败');
      }
    },
    logoutAndGo() {
      this.$store.dispatch('logout');
      this.$router.replace({ name: 'login' });
    }
  }
};
</script>
