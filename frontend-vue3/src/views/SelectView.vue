<template>
  <section class="page">
    <div v-if="demo.error" class="card api-error">
      <b>接口加载失败</b>
      <span>{{ demo.error }}</span>
    </div>
    <div v-if="demo.stage === 'major'">
      <div class="card activity-card">
        <div class="activity-row">
          <div class="activity-main">
            <h3>{{ activity.title }}</h3>
            <p>{{ activity.school }} · 第一轮选题。每名学生仅可最终确认 1 个题目。</p>
          </div>
          <div class="activity-metric">
            <span>开放时间</span>
            <b>{{ activity.openAt }}</b>
          </div>
          <div class="activity-metric">
            <span>截止时间</span>
            <b>{{ activity.deadline }}</b>
          </div>
          <div class="activity-metric">
            <span>当前状态</span>
            <b :class="`activity-status-${activity.status}`">
              {{ activityStatusText }}
            </b>
          </div>
        </div>
      </div>

      <div v-if="!isActivityOpen" class="card closed-card">
        <b>{{ closedTitle }}</b>
        <span>{{ closedMessage }}</span>
      </div>

      <div class="major-lower-grid">
        <div class="card major-panel">
          <div class="major-panel-top">
            <div>
              <h3 class="section-title">选择专业方向</h3>
              <p>专业方向将用于筛选可选题目，进入选题后仍可返回修改。</p>
            </div>
            <span class="small muted">单选 · 共 {{ majorList.length }} 个方向</span>
          </div>

          <div class="major-list">
            <button
              v-for="major in majorList"
              :key="major.name"
              type="button"
              class="major-option"
              :class="{ selected: demo.major === major.name }"
              @click="chooseMajor(major.name)"
            >
              <span class="radio" />
              <h4>{{ major.name }}</h4>
              <p>{{ major.description }}</p>
            </button>
          </div>

          <div class="major-footer">
            <span class="muted small">{{ majorHint }}</span>
            <button class="btn primary" :disabled="!canEnter" @click="enterTopicsAction">进入选题</button>
          </div>
        </div>

        <aside>
          <div class="card profile-card">
            <div class="profile-head">
              <div class="avatar-lg">{{ studentProfile.name.slice(0, 1) }}</div>
              <div>
                <h3>{{ studentProfile.name }}</h3>
                <div class="muted small">{{ studentProfile.studentNo }}</div>
              </div>
            </div>
          <div class="profile-list">
              <div class="profile-row"><span>学院</span><b>{{ studentProfile.college }}</b></div>
              <div class="profile-row"><span>专业</span><b>{{ studentProfile.major }}</b></div>
              <div class="profile-row"><span>年级</span><b>{{ studentProfile.grade }}</b></div>
              <div class="profile-row"><span>当前状态</span><b :style="{ color: profileStateColor }">{{ profileStateText }}</b></div>
            </div>
            <div class="notice-box">
              <b>选题提示</b>
              {{ isActivityOpen ? '进入选题后先“锁定”题目，锁定成功后需在倒计时结束前进行最终确认。' : '当前选题活动不可操作，只能查看已有选题结果。' }}
            </div>
          </div>
        </aside>
      </div>
    </div>

    <div v-else id="topicStage">
      <div class="card major-current">
        <div class="left">
          <div class="icon"><Tickets /></div>
          <div>
            <strong>当前专业：<span>{{ demo.major }}</span></strong>
            <span>可浏览、搜索、筛选并锁定符合条件的论文题目</span>
          </div>
        </div>
        <button class="btn" :disabled="hasSelection || hasLock || !isActivityOpen" @click="changeMajor">修改专业</button>
      </div>

      <div v-if="hasLock" class="lock-strip">
        <div>
          <strong>题目已临时锁定：{{ lockedName }}</strong>
          <span>锁定剩余 {{ lockLeftText }}，请在倒计时结束前确认选题。</span>
        </div>
        <div class="lock-actions">
          <div class="lock-countdown">{{ lockLeftText }}</div>
          <button type="button" class="btn" :disabled="!isActivityOpen || confirmingSelection" @click.stop="releaseLockAction">释放锁定</button>
          <button type="button" class="btn primary" :disabled="!isActivityOpen || confirmingSelection" @click.stop="openConfirmSelectionDialog">
            {{ confirmingSelection ? '确认中' : '确认选题' }}
          </button>
        </div>
      </div>

      <div class="card filter-card">
        <div class="search-row">
          <div class="search-wrap">
            <span class="search-icon" aria-hidden="true" />
            <input v-model="searchText" placeholder="搜索论文题目" />
          </div>
          <div class="count-text">共 <b>{{ filteredTopics.length }}</b> 个题目</div>
        </div>
        <div class="filters">
          <button
            v-for="item in filterOptions"
            :key="item.value"
            class="filter-chip"
            :class="{ active: demo.filter === item.value }"
            @click="demo.filter = item.value"
          >
            {{ item.label }}
          </button>
          <div class="sort-wrap">
            <span class="small muted">排序</span>
            <el-select v-model="demo.sort" class="sort-select" size="small" aria-label="排序">
              <el-option label="默认排序" value="default" />
              <el-option label="剩余名额" value="quota" />
            </el-select>
          </div>
        </div>
      </div>

      <div class="card table-card">
        <table>
          <colgroup>
            <col class="col-index" />
            <col class="col-title" />
            <col class="col-type" />
            <col class="col-major" />
            <col class="col-quota" />
            <col class="col-status" />
            <col class="col-action" />
          </colgroup>
          <thead>
            <tr>
              <th>序号</th>
              <th>论文题目</th>
              <th>题目类型</th>
              <th>专业方向</th>
              <th>名额</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(topic, index) in pagedTopics" :key="topic.id">
              <td><div class="topic-no">{{ (currentPage - 1) * pageSize + index + 1 }}</div></td>
              <td><div class="topic-title">{{ topic.title }}</div></td>
              <td><span class="badge" :class="topic.type === '自拟题' ? 'blue' : 'gray'">{{ topic.type }}</span></td>
              <td>
                <div class="major-tags">
                  <span v-for="major in topicMajorTags(topic)" :key="`${topic.id}-${major}`" class="badge blue">{{ major }}</span>
                </div>
              </td>
              <td><span class="quota" :class="{ full: topic.left <= 0 }">{{ topic.left }}/{{ topic.cap }}</span></td>
              <td><span class="badge" :class="topic.left <= 0 ? 'red' : 'green'">{{ topic.left <= 0 ? '已满' : '有名额' }}</span></td>
              <td>
                <button v-if="hasSelection && selectedTopicId === topic.id" class="btn op-btn selected-state" disabled>已选中</button>
                <button v-else-if="!isActivityOpen" class="btn op-btn" disabled>{{ unavailableActionText }}</button>
                <button v-else-if="topic.left <= 0" class="btn op-btn" disabled>已满</button>
                <button v-else-if="hasSelection" class="btn op-btn selected-state" disabled>已选</button>
                <button v-else-if="hasLock" class="btn op-btn locked" disabled>已锁定</button>
                <button v-else class="btn primary op-btn" @click="lockTopicAction(topic)">锁定</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div class="pagination">
          <span>共 {{ filteredTopics.length }} 条</span>
          <div class="pages">
            <button class="page-btn" :disabled="currentPage <= 1" @click="currentPage -= 1">‹</button>
            <button
              v-for="page in pageCount"
              :key="page"
              class="page-btn"
              :class="{ active: currentPage === page }"
              @click="currentPage = page"
            >
              {{ page }}
            </button>
            <button class="page-btn" :disabled="currentPage >= pageCount" @click="currentPage += 1">›</button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Tickets } from '@element-plus/icons-vue';
import { activity as fallbackActivity, majorOptions as fallbackMajorOptions, studentProfile as fallbackStudentProfile } from '@/data/demo';
import {
  backToMajorStage,
  confirmSelection,
  demoState as demo,
  enterTopicStage,
  isLockActive,
  loadStudentSnapshot,
  lockedTopic,
  lockEnd,
  lockTopic,
  releaseLock,
  selectedTopic,
  selectedTopicId,
  setMajor,
  topicMajorTags,
  visibleTopics
} from '@/store/demo';
import { formatDuration } from '@/utils/format';
import type { Topic, TopicFilter } from '@/types';

const filterOptions: Array<{ label: string; value: TopicFilter }> = [
  { label: '全部', value: 'all' },
  { label: '有名额', value: 'available' },
  { label: '固定题', value: 'fixed' },
  { label: '自拟题', value: 'custom' }
];

const searchText = computed({
  get: () => demo.search,
  set: (value: string) => {
    demo.search = value;
  }
});

function normalizeActivityStatus(source: { status?: string; phase?: string; open_at?: string; close_at?: string } | null | undefined) {
  if (!source) return fallbackActivity.status;
  if (source.status === 'ended' || source.phase === 'ended') return 'ended';
  if (source.status === 'paused') return 'paused';
  const now = Date.now();
  const openAt = source.open_at ? new Date(source.open_at).getTime() : 0;
  const closeAt = source.close_at ? new Date(source.close_at).getTime() : 0;
  if (closeAt && now >= closeAt) return 'ended';
  if (openAt && now < openAt) return 'not_started';
  if (source.status === 'published' || source.phase === 'ongoing') return 'ongoing';
  return 'not_started';
}

const activity = computed(() => {
  const source = demo.mine?.activity;
  if (!source) return fallbackActivity;
  return {
    title: source.name,
    school: demo.mine?.student?.major_name || fallbackActivity.school,
    openAt: source.open_at.replace('T', ' ').slice(0, 16),
    deadline: source.close_at.replace('T', ' ').slice(0, 16),
    status: normalizeActivityStatus(source),
    progress: fallbackActivity.progress
  };
});

const studentProfile = computed(() => {
  const source = demo.mine?.student;
  if (!source) return fallbackStudentProfile;
  return {
    name: source.name,
    studentNo: source.student_no,
    college: fallbackStudentProfile.college,
    major: source.major_name,
    grade: source.grade
  };
});

const majorList = computed(() => fallbackMajorOptions);
const isActivityOpen = computed(() => activity.value.status === 'ongoing');
const activityStatusText = computed(() => {
  if (activity.value.status === 'ongoing') return '进行中';
  if (activity.value.status === 'paused') return '已暂停';
  return activity.value.status === 'not_started' ? '未开始' : '已结束';
});
const closedTitle = computed(() => {
  if (activity.value.status === 'not_started') return '选题活动尚未开始';
  if (activity.value.status === 'paused') return '选题活动已暂停';
  return '选题活动已结束';
});
const closedMessage = computed(() =>
  activity.value.status === 'not_started'
    ? '当前只能查看活动信息，开放后才可以锁定和确认题目。'
    : activity.value.status === 'paused'
      ? '活动暂时暂停，恢复后才可以继续锁定和确认题目。'
    : '当前只能查看活动信息和已有结果，不能继续选择、锁定或确认题目。'
);
const canEnter = computed(() => Boolean(demo.major) && isActivityOpen.value);
const hasSelection = computed(() => Boolean(selectedTopic.value));
const hasLock = computed(() => isLockActive());
const lockedName = computed(() => lockedTopic.value?.title || '当前题目');
const lockLeftText = computed(() => formatDuration(Math.max(0, lockEnd.value - demo.now)));

const profileStateText = computed(() => {
  if (!isActivityOpen.value && !hasSelection.value) {
    if (activity.value.status === 'not_started') return '未开始未选题';
    if (activity.value.status === 'paused') return '活动已暂停';
    return '已截止未选题';
  }
  if (hasSelection.value) return '已选题';
  if (hasLock.value) return '临时锁定';
  return '未选题';
});

const profileStateColor = computed(() => {
  if (hasSelection.value) return '#7b61ff';
  if (hasLock.value) return '#d8880b';
  return '#d8880b';
});

const majorHint = computed(() => {
  if (!isActivityOpen.value) {
    if (activity.value.status === 'not_started') return '活动尚未开始，不能进入选题';
    if (activity.value.status === 'paused') return '活动已暂停，不能继续选题';
    return '活动已结束，不能继续选题';
  }
  if (!demo.major) return '请选择一个专业方向后继续';
  return `已选择：${demo.major}`;
});
const unavailableActionText = computed(() => {
  if (activity.value.status === 'not_started') return '未开始';
  if (activity.value.status === 'paused') return '已暂停';
  return '已截止';
});

const filteredTopics = computed(() => visibleTopics());
const pageSize = 10;
const currentPage = ref(1);
const confirmingSelection = ref(false);
const expiredReservationRefreshKey = ref('');
const pageCount = computed(() => Math.max(1, Math.ceil(filteredTopics.value.length / pageSize)));
const pagedTopics = computed(() => {
  const start = (currentPage.value - 1) * pageSize;
  return filteredTopics.value.slice(start, start + pageSize);
});

async function chooseMajor(name: string) {
  if (!isActivityOpen.value) {
    ElMessage.warning('当前选题活动不可操作。');
    return;
  }
  if (hasSelection.value) {
    ElMessage.warning('如需修改专业，请先在“我的选题”中取消当前选题。');
    return;
  }
  if (hasLock.value) {
    ElMessage.warning('请先确认或释放已锁定题目，再修改专业。');
    return;
  }
  setMajor(name);
}

function enterTopicsAction() {
  if (!isActivityOpen.value) {
    ElMessage.warning(activity.value.status === 'not_started' ? '选题活动尚未开始。' : activity.value.status === 'paused' ? '选题活动已暂停。' : '选题活动已结束。');
    return;
  }
  if (enterTopicStage()) {
    ElMessage.success('已进入题目列表');
  }
}

function changeMajor() {
  if (hasSelection.value || hasLock.value) {
    ElMessage.warning('请先处理当前选题或锁定题目，再修改专业。');
    return;
  }
  backToMajorStage();
}

async function lockTopicAction(topic: Topic) {
  if (!isActivityOpen.value) {
    ElMessage.warning(activity.value.status === 'paused' ? '选题活动已暂停，不能锁定题目。' : '选题活动不可操作，不能锁定题目。');
    return;
  }
  if (hasSelection.value) {
    ElMessage.warning('你已经完成选题。');
    return;
  }
  try {
    if (!(await lockTopic(topic))) {
      ElMessage.warning('当前题目不可锁定。');
      return;
    }
  } catch (error) {
    await loadStudentSnapshot().catch(() => undefined);
    ElMessage.warning(error instanceof Error ? error.message : '当前题目不可锁定。');
    return;
  }
  ElMessage.info('你可以稍后再确认选题');
}

async function openConfirmSelectionDialog() {
  if (confirmingSelection.value) return;
  if (!isActivityOpen.value) {
    ElMessage.warning(activity.value.status === 'paused' ? '选题活动已暂停，不能确认选题。' : '选题活动不可操作，不能确认选题。');
    return;
  }
  if (!hasLock.value) {
    ElMessage.warning('临时锁定已失效，请重新锁定题目。');
    return;
  }
  try {
    await ElMessageBox.confirm(`确认选择《${lockedName.value}》作为最终毕业论文选题？`, '确认选题', {
      confirmButtonText: '确认选题',
      cancelButtonText: '再想想',
      type: 'success'
    });
  } catch {
    return;
  }
  await confirmSelectionAction();
}

async function confirmSelectionAction() {
  if (confirmingSelection.value) return;
  if (!isActivityOpen.value) {
    ElMessage.warning(activity.value.status === 'paused' ? '选题活动已暂停，不能确认选题。' : '选题活动不可操作，不能确认选题。');
    return;
  }
  if (!hasLock.value) {
    ElMessage.warning('临时锁定已失效，请重新锁定题目。');
    return;
  }
  confirmingSelection.value = true;
  try {
    if (!(await confirmSelection())) {
      ElMessage.error('确认失败，请重试。');
      return;
    }
    ElMessage.success('选题成功，结果已保存。');
  } catch (error) {
    await loadStudentSnapshot().catch(() => undefined);
    ElMessage.warning(error instanceof Error ? error.message : '确认失败，请重试。');
  } finally {
    confirmingSelection.value = false;
  }
}

async function releaseLockAction() {
  try {
    if (await releaseLock()) {
      ElMessage.success('已释放锁定');
    } else {
      ElMessage.warning('当前没有有效锁定');
    }
  } catch (error) {
    await loadStudentSnapshot().catch(() => undefined);
    ElMessage.warning(error instanceof Error ? error.message : '释放锁定失败');
  }
}

watch(
  () => (demo.mine?.reservation && !demo.mine.selection ? Math.max(0, lockEnd.value - demo.now) : null),
  async (left) => {
    const reservation = demo.mine?.reservation;
    if (left === 0 && reservation) {
      const refreshKey = `${reservation.id}:${reservation.expires_at}`;
      if (expiredReservationRefreshKey.value === refreshKey) return;
      expiredReservationRefreshKey.value = refreshKey;
      ElMessage.warning('临时锁定已失效，题目名额已自动释放。');
      await loadStudentSnapshot().catch(() => undefined);
    }
  }
);

watch(
  () => [demo.major, demo.search, demo.filter, demo.sort],
  () => {
    currentPage.value = 1;
  }
);

watch(pageCount, (count) => {
  if (currentPage.value > count) currentPage.value = count;
});

onMounted(() => {
  loadStudentSnapshot().catch(() => {
    ElMessage.error(demo.error || '学生端接口加载失败');
  });
});
</script>
