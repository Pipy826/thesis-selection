<template>
  <div class="stage">
    <div class="phone-wrap">
      <div class="phone">
        <div class="phone-content">
          <header class="mobile-topbar">
            <div class="mobile-brand">
              <span class="mobile-brand-icon"><i class="el-icon-collection-tag" /></span>
              <span class="mobile-title">论文选题</span>
            </div>
            <button class="mobile-logout" @click="logoutAndGo">退出</button>
          </header>
          <nav class="mobile-tabs">
            <button class="mobile-tab active">选题</button>
            <button class="mobile-tab" @click="$router.push({ name: 'student-mine' })">我的选题</button>
          </nav>

          <main
            ref="topicScroll"
            class="mobile-scroll"
            @touchstart="handlePullStart"
            @touchmove="handlePullMove"
            @touchend="handlePullEnd"
            @touchcancel="handlePullCancel"
            @scroll="handleScroll"
          >
            <div class="pull-refresh" :class="{ active: pullDistance >= pullThreshold, refreshing: pullingRefresh }" :style="pullRefreshStyle">
              <i class="el-icon-refresh" />
              <span>{{ pullRefreshText }}</span>
            </div>
            <div class="pull-content" :style="pullContentStyle">
            <template v-if="!majorStepDone">
              <section class="hero-card major-hero-card">
                <div class="hero-top">
                  <span class="hero-kicker">{{ heroGrade }}</span>
                  <span class="status-pill" :class="activityPhase">{{ activityStatusText }}</span>
                </div>
                <div class="hero-main">
                  <div class="hero-title">{{ activityTitle }}</div>
                  <div class="hero-sub">{{ activityDescription }}</div>
                </div>
                <div class="hero-foot">
                  <div>
                    <div class="hero-major">{{ studentMajor }}</div>
                    <div class="hero-student">{{ studentName }} · {{ studentNo }}</div>
                  </div>
                  <div class="deadline"><span>开始 {{ activityStart }}</span><strong>截止 {{ activityDeadline }}</strong></div>
                </div>
              </section>

              <section class="major-step-head">
                <h3>请选择专业方向</h3>
              </section>

              <div class="major-option-list">
                <button
                  v-for="(item, index) in majorOptions"
                  :key="item.value"
                  class="major-option"
                  :class="{ active: selectedMajorDirection === item.value }"
                  @click="selectMajorDirection(item.value)"
                >
                  <span class="major-index">{{ index + 1 }}</span>
                  <i :class="item.icon" />
                  <strong>{{ item.label }}</strong>
                  <span class="major-check"><i class="el-icon-check" /></span>
                </button>
              </div>

              <div class="major-tip">
                <i class="el-icon-info" />
                <span>请选择专业方向，系统将根据所选方向展示可选论文题目。</span>
              </div>

              <button class="enter-topic-btn" :disabled="!selectedMajorDirection" @click="enterTopicList">进入选题</button>
            </template>

            <template v-else>
              <section class="phase-card major-current-card" :class="activityPhase">
                <div class="phase-icon"><i class="el-icon-school" /></div>
                <div class="phase-main">
                  <strong>当前专业：{{ selectedMajorLabel }}</strong>
                  <span>{{ phaseDescription }}</span>
                </div>
                <button class="change-major-btn" @click="changeMajorDirection">修改专业</button>
              </section>

              <section v-if="currentReservation" class="locked-top-card">
                <div>
                  <strong>题目已临时锁定</strong>
                  <span>{{ reservationCountdownText || '请完成唯一一次最终确认' }}</span>
                </div>
                <div class="locked-top-actions">
                  <button class="release-lock top" @click="releaseLock">释放锁定</button>
                  <button class="confirm-lock top" @click="confirmOpen = true">确认选题</button>
                </div>
              </section>

              <div class="section-head">
                <div class="section-title">可选论文题目</div>
                <div class="section-meta">共 {{ visibleTopics.length }} 个</div>
              </div>

              <div class="search-box">
                <i class="el-icon-search" />
                <input v-model="search" placeholder="搜索题目">
              </div>

              <div class="chips">
                <button
                  v-for="item in filters"
                  :key="item.value"
                  class="chip"
                  :class="{ active: filter === item.value }"
                  @click="filter = item.value"
                >{{ item.label }}</button>
              </div>

              <div v-loading="loading" class="topic-list topic-list-compact">
                <article v-for="(topic, index) in shownTopics" :key="topic.id" class="white-card topic-card">
                  <span class="topic-row-index">{{ index + 1 }}</span>
                  <div class="topic-row-main">
                    <div class="topic-title">{{ topic.title }}</div>
                    <div class="topic-tags">
                      <span class="tag">{{ topicTypeLabel(topic) }}</span>
                      <span v-for="major in topicMajorTags(topic)" :key="`${topic.id}-${major}`" class="tag blue">{{ major }}</span>
                    </div>
                  </div>
                  <div class="topic-row-action">
                    <span class="remain">余 <b>{{ topic.remaining }}</b>/{{ topic.capacity }}</span>
                    <button
                      class="small-btn primary list-select-btn"
                      :class="{ selected: isSelectedTopic(topic), full: !isSelectedTopic(topic) && (topic.remaining <= 0 || !canSelect), locked: !isSelectedTopic(topic) && currentReservation }"
                      :disabled="isSelectedTopic(topic) || !canSelect || topic.remaining <= 0 || currentReservation || currentSelection"
                      @click="reserve(topic)"
                    >{{ listTopicActionText(topic) }}</button>
                  </div>
                </article>

                <div v-if="!visibleTopics.length" class="white-card empty-card">
                  <div class="empty-icon"><i class="el-icon-search" /></div>
                  <h3>没有匹配的题目</h3>
                  <p>请更换搜索关键词或筛选条件。</p>
                </div>
              </div>
            </template>
            </div>
          </main>

          <button v-if="majorStepDone && showBackTop" class="mobile-back-top" @click="scrollToTop">
            <i class="el-icon-top" />
            <span>顶部</span>
          </button>

        </div>
      </div>
    </div>

    <div v-if="confirmOpen" class="confirm-mask" @click.self="confirmOpen = false">
      <section class="confirm-sheet">
        <div class="sheet-handle" />
        <h3>确认选题</h3>
        <p>确认后将形成正式选题结果。</p>
        <div class="confirm-topic">{{ reservedTopicTitle }}</div>
        <div class="sheet-actions">
          <button class="ghost-btn" @click="confirmOpen = false">再看看</button>
          <button class="primary-btn" @click="confirm">确认提交</button>
        </div>
      </section>
    </div>

  </div>
</template>

<script>
import { mapActions, mapState } from 'vuex';

export default {
  name: 'StudentTopics',
  data() {
    return {
      search: '',
      filter: 'all',
      confirmOpen: false,
      nowMs: Date.now(),
      lastBoundaryKey: '',
      lastReservationExpiryKey: '',
      clockTimer: null,
      pullStartY: null,
      pullDistance: 0,
      pullThreshold: 64,
      pullingRefresh: false,
      pullReturning: false,
      pullReturnTimer: null,
      showBackTop: false,
      displayLimit: 6,
      selectedMajorDirection: localStorage.getItem('student_major_direction') || '',
      majorStepDone: Boolean(localStorage.getItem('student_major_direction')),
      majorOptions: [
        { value: '数据科学与大数据技术', label: '数据科学与大数据技术', icon: 'el-icon-data-analysis' },
        { value: '信息安全', label: '信息安全', icon: 'el-icon-lock' },
        { value: '网络安全与执法', label: '网络安全与执法', icon: 'el-icon-monitor' },
        { value: '信息安全（含专升本）', label: '信息安全（含专升本）', icon: 'el-icon-school' },
        { value: '不限专业', label: '不限专业', icon: 'el-icon-menu' }
      ],
      filters: [
        { value: 'all', label: '全部' },
        { value: 'available', label: '有名额' },
        { value: 'fixed', label: '固定题' },
        { value: 'custom', label: '自拟题' }
      ]
    };
  },
  computed: {
    ...mapState(['topics', 'activity', 'studentProfile', 'currentReservation', 'currentSelection', 'loading']),
    activityTitle() {
      return this.activity ? this.activity.name : '毕业论文选题活动';
    },
    activityDescription() {
      return this.activity && this.activity.description ? this.activity.description : '开放选题';
    },
    heroGrade() {
      const grade = this.studentProfile && this.studentProfile.grade
        ? this.studentProfile.grade
        : this.activity && this.activity.grade;
      return grade ? `${grade}届本科生` : '本科生';
    },
    studentMajor() {
      return this.studentProfile && this.studentProfile.major_name ? this.studentProfile.major_name : '-';
    },
    studentName() {
      return this.studentProfile && this.studentProfile.name ? this.studentProfile.name : '-';
    },
    studentNo() {
      return this.studentProfile && this.studentProfile.student_no ? this.studentProfile.student_no : '-';
    },
    activityPhase() {
      return this.activity ? this.activity.phase : 'not_started';
    },
    canSelect() {
      return this.activityPhase === 'ongoing';
    },
    activityStatusText() {
      const labels = { not_started: '未开始', ongoing: '进行中', ended: '已结束' };
      return labels[this.activityPhase] || '-';
    },
    phaseTitle() {
      if (this.activityPhase === 'not_started') return '选题尚未开始';
      if (this.activityPhase === 'ended') return '本轮选题已结束';
      return '选题进行中';
    },
    phaseDescription() {
      if (this.activityPhase === 'not_started') return '开始后请刷新页面进入选题';
      if (this.activityPhase === 'ended') return '题目仅供查看，可前往“我的选题”查看结果';
      return '可浏览、搜索、筛选并进行选题操作';
    },
    selectedMajorLabel() {
      const option = this.majorOptions.find(item => item.value === this.selectedMajorDirection);
      return option ? option.label : this.selectedMajorDirection || '-';
    },
    activityDeadline() {
      if (!this.activity || !this.activity.close_at) return '-';
      const date = new Date(this.activity.close_at);
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      return `${year}-${month}-${day}`;
    },
    activityStart() {
      return this.formatDateTime(this.activity && this.activity.open_at);
    },
    visibleTopics() {
      const keyword = this.search.trim().toLowerCase();
      return this.topics.filter(topic => {
        const matchesKeyword = !keyword || `${topic.title}${topic.topic_type}${topic.major_name}`.toLowerCase().includes(keyword);
        const matchesMajor = this.matchesSelectedMajor(topic);
        const matchesFilter = this.filter === 'all'
          || (this.filter === 'available' && topic.remaining > 0)
          || (this.filter === 'fixed' && !this.isCustomTopic(topic))
          || (this.filter === 'custom' && this.isCustomTopic(topic));
        return matchesKeyword && matchesMajor && matchesFilter;
      });
    },
    shownTopics() {
      return this.visibleTopics.slice(0, this.displayLimit);
    },
    hasMoreTopics() {
      return this.visibleTopics.length > this.displayLimit;
    },
    reservedTopicTitle() {
      if (!this.currentReservation) return '';
      const topic = this.topics.find(item => item.id === this.currentReservation.topic_id);
      return topic ? topic.title : '当前题目';
    },
     reservationCountdownText() {
       if (!this.currentReservation || !this.currentReservation.expires_at) return '';
       const expiresMs = this.parseReservationExpiresMs(this.currentReservation.expires_at);
       if (Number.isNaN(expiresMs)) return '';
       const seconds = Math.max(0, Math.floor((expiresMs - this.nowMs) / 1000));
       return `锁定剩余 ${this.formatDuration(seconds)}`;
      },
      topicActionText() {
        if (this.currentSelection) return '已完成选题';
        if (this.currentReservation) return '已有锁定';
        return this.canSelect ? '立即选题' : this.activityStatusText;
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
    this.loadTopics();
    this.clockTimer = window.setInterval(this.updateClock, 1000);
  },
  beforeDestroy() {
    window.clearInterval(this.clockTimer);
    window.clearTimeout(this.pullReturnTimer);
  },
  watch: {
    search() {
      this.resetDisplayLimit();
    },
    filter() {
      this.resetDisplayLimit();
    },
    topics() {
      this.resetDisplayLimit();
    },
    selectedMajorDirection() {
      this.resetDisplayLimit();
    }
  },
  methods: {
    ...mapActions(['loadStudentMine', 'loadTopics', 'reserveTopic', 'confirmCurrent', 'releaseCurrentReservation']),
    parseReservationExpiresMs(value) {
      if (!value) return NaN;
      const text = String(value);
      const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/.test(text);
      return new Date(hasTimezone ? text : `${text}Z`).getTime();
    },
    formatDateTime(value) {
      if (!value) return '-';
      const date = new Date(value);
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      const hours = String(date.getHours()).padStart(2, '0');
      const minutes = String(date.getMinutes()).padStart(2, '0');
      return `${date.getFullYear()}-${month}-${day} ${hours}:${minutes}`;
    },
    formatDuration(seconds) {
      const days = Math.floor(seconds / 86400);
      const hours = Math.floor((seconds % 86400) / 3600);
      const minutes = Math.floor((seconds % 3600) / 60);
      const remainingSeconds = seconds % 60;
      if (days) return `${days}天 ${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
      return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(remainingSeconds).padStart(2, '0')}`;
    },
    updateClock() {
      this.nowMs = Date.now();
      this.refreshExpiredReservation();
      if (!this.activity) return;
      const target = this.activityPhase === 'not_started' ? this.activity.open_at : this.activity.close_at;
      if (!target || new Date(target).getTime() > this.nowMs) return;
      const boundaryKey = `${this.activityPhase}:${target}`;
      if (boundaryKey === this.lastBoundaryKey) return;
      this.lastBoundaryKey = boundaryKey;
      Promise.all([this.loadStudentMine(), this.loadTopics()]).catch(error => this.$message.error(error.message));
    },
    refreshExpiredReservation() {
      if (!this.currentReservation || !this.currentReservation.expires_at) return;
      const expiresMs = this.parseReservationExpiresMs(this.currentReservation.expires_at);
      if (Number.isNaN(expiresMs) || expiresMs > this.nowMs) return;
      const expiryKey = `${this.currentReservation.id}:${this.currentReservation.expires_at}`;
      if (expiryKey === this.lastReservationExpiryKey) return;
      this.lastReservationExpiryKey = expiryKey;
      Promise.all([this.loadStudentMine(), this.loadTopics()]).catch(error => this.$message.error(error.message));
    },
    isPullAtTop() {
      return !this.$refs.topicScroll || this.$refs.topicScroll.scrollTop <= 0;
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
        await Promise.all([this.loadStudentMine(), this.loadTopics()]);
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
    handleScroll() {
      const scroll = this.$refs.topicScroll;
      this.showBackTop = Boolean(scroll && scroll.scrollTop > 260);
      this.loadMoreTopicsIfNeeded();
    },
    scrollToTop() {
      const scroll = this.$refs.topicScroll;
      if (!scroll) return;
      scroll.scrollTo({ top: 0, behavior: 'smooth' });
      this.showBackTop = false;
    },
    resetDisplayLimit() {
      this.displayLimit = 6;
    },
    loadMoreTopicsIfNeeded() {
      const scroll = this.$refs.topicScroll;
      if (!scroll || !this.hasMoreTopics) return;
      const distanceToBottom = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight;
      if (distanceToBottom <= 120) {
        this.displayLimit += 6;
      }
    },
    selectMajorDirection(value) {
      this.selectedMajorDirection = value;
    },
    enterTopicList() {
      if (!this.selectedMajorDirection) {
        this.$message.warning('请先选择专业方向');
        return;
      }
      localStorage.setItem('student_major_direction', this.selectedMajorDirection);
      this.majorStepDone = true;
      this.resetDisplayLimit();
    },
    changeMajorDirection() {
      this.majorStepDone = false;
      this.resetDisplayLimit();
      this.$nextTick(() => {
        if (this.$refs.topicScroll) this.$refs.topicScroll.scrollTop = 0;
      });
    },
    isCustomTopic(topic) {
      return Boolean(topic && (`${topic.topic_type}${topic.title}`.includes('自拟')));
    },
    topicMajorTags(topic) {
      const majorName = topic && topic.major_name ? topic.major_name : '不限专业';
      const knownTags = this.extractKnownMajorTags(majorName);
      if (knownTags.length) return knownTags;
      const tags = String(majorName)
        .split(/[+、，,；;/\s]+/)
        .map(item => this.normalizeMajorDirection(item))
        .filter(Boolean);
      return [...new Set(tags)];
    },
    extractKnownMajorTags(value) {
      const compact = String(value || '').replace(/\s+/g, '');
      if (!compact) return [];
      if (compact.includes('不限')) return ['不限专业'];
      const tags = [];
      if (compact.includes('数据科学与大数据技术') || compact.includes('数据科学与大数据专业') || compact.includes('大数据专业')) {
        tags.push('数据科学与大数据技术');
      }
      if (compact.includes('网络安全与执法')) {
        tags.push('网络安全与执法');
      }
      if (compact.includes('信息安全（含专升本）') || compact.includes('信息安全(含专升本)')) {
        tags.push('信息安全（含专升本）');
      }
      const withoutUpgrade = compact
        .replace(/信息安全[（(]含专升本[）)]/g, '')
        .replace(/信安[（(]含专升本[）)]/g, '');
      if (withoutUpgrade.includes('信息安全') || withoutUpgrade.includes('信安')) {
        tags.push('信息安全');
      }
      return [...new Set(tags)];
    },
    normalizeMajorDirection(value) {
      const text = String(value || '').trim();
      const compact = text.replace(/\s+/g, '');
      if (!compact) return '';
      if (compact.includes('不限')) return '不限专业';
      if (compact.includes('专升本') && (compact.includes('信息安全') || compact.includes('信安'))) return '信息安全（含专升本）';
      if (compact.includes('数据科学') || compact.includes('大数据')) return '数据科学与大数据技术';
      if (compact.includes('网络安全') || compact.includes('网安')) return '网络安全与执法';
      if (compact.includes('信息安全') || compact.includes('信安')) return '信息安全';
      return text;
    },
    topicMatchesSelectedMajor(selected, major) {
      if (!selected) return false;
      if (selected === '信息安全') return major === '信息安全' || major === '信息安全（含专升本）';
      if (selected === '不限专业') return major === '不限专业';
      return major === selected;
    },
    matchesSelectedMajor(topic) {
      const selected = this.normalizeMajorDirection(this.selectedMajorDirection);
      const majors = this.topicMajorTags(topic);
      return majors.some(major => this.topicMatchesSelectedMajor(selected, major));
    },
    topicTypeLabel(topic) {
      return this.isCustomTopic(topic) ? '自拟题' : '固定题';
    },
    isSelectedTopic(topic) {
      return Boolean(this.currentSelection && topic && this.currentSelection.topic_id === topic.id);
    },
    listTopicActionText(topic) {
      if (this.isSelectedTopic(topic)) return '已选中';
      if (topic.remaining <= 0) return '已满';
      if (this.currentSelection) return '已选';
      if (this.currentReservation) return '已锁定';
      return this.canSelect ? '锁定' : this.activityStatusText;
    },
     async reserve(topic) {
       if (!this.canSelect) {
         this.$message.warning(this.activityStatusText);
         return;
       }
        if (this.currentSelection) {
          this.$message.warning('你已经完成选题，如需更换请先到“我的选题”取消');
          return;
        }
        if (this.currentReservation) {
          this.$message.warning('已有临时锁定，请先完成确认或等待锁定释放');
          return;
        }
       try {
        await this.reserveTopic(topic.id);
        this.$message.success('已临时锁定，请完成最终确认');
      } catch (error) {
        this.$message.error(error.message);
      }
    },
    async confirm() {
      try {
        await this.confirmCurrent();
        this.confirmOpen = false;
        this.$message.success('选题确认成功');
      } catch (error) {
        this.$message.error(error.message);
      }
    },
    async releaseLock() {
      try {
        await this.releaseCurrentReservation();
        this.$message.success('已释放锁定');
      } catch (error) {
        await Promise.all([this.loadStudentMine(), this.loadTopics()]).catch(() => undefined);
        this.$message.error(error.message || '释放锁定失败');
      }
    },
    logoutAndGo() {
      this.$store.dispatch('logout');
      this.$router.replace({ name: 'login' });
    }
  }
};
</script>
