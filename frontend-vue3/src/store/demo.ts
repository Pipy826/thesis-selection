import { computed, reactive } from 'vue';
import {
  cancelStudentSelection,
  confirmReservation,
  createReservation,
  fetchStudentMine,
  fetchStudentTopics,
  releaseReservation,
  type StudentMineDto,
  type StudentTopicDto
} from '@/api/student';
import type { Topic, TopicFilter, TopicSort } from '@/types';

const keys = {
  major: 'desk_thesis_major',
  stage: 'desk_thesis_stage'
} as const;

function readString(key: string, fallback = '') {
  return window.localStorage.getItem(key) ?? fallback;
}

function persistStage() {
  window.localStorage.setItem(keys.major, demoState.major);
  window.localStorage.setItem(keys.stage, demoState.stage);
}

function normalizeTopicType(type: string, title = ''): '固定题' | '自拟题' {
  if (`${type}${title}`.includes('自拟') || type === 'custom') return '自拟题';
  return '固定题';
}

export function toUiTopic(topic: StudentTopicDto): Topic {
  return {
    id: topic.id,
    title: topic.title,
    type: normalizeTopicType(topic.topic_type, topic.title),
    major: topic.major_name || '不限专业',
    cap: topic.capacity,
    left: topic.remaining,
    topicNo: topic.topic_no,
    teacherName: topic.teacher_name,
    teacherDepartment: topic.teacher_department,
    intro: topic.intro,
    requirements: topic.requirements,
    status: topic.status
  };
}

export const demoState = reactive({
  major: readString(keys.major),
  stage: (readString(keys.stage, 'major') || 'major') as 'major' | 'topics',
  filter: 'all' as TopicFilter,
  search: '',
  sort: 'default' as TopicSort,
  now: Date.now(),
  loading: false,
  error: '',
  topics: [] as StudentTopicDto[],
  mine: null as StudentMineDto | null
});

export const uiTopics = computed(() => demoState.topics.map(toUiTopic));

export const selectedTopic = computed(() => {
  const selection = demoState.mine?.selection;
  if (!selection) return null;
  return {
    id: selection.topic.id,
    title: selection.topic.title,
    type: normalizeTopicType(selection.topic.topic_type, selection.topic.title),
    major: selection.topic.major_name || '不限专业',
    cap: 1,
    left: 0,
    topicNo: selection.topic.topic_no,
    teacherName: selection.topic.teacher_name,
    teacherDepartment: selection.topic.teacher_department,
    intro: selection.topic.intro,
    requirements: selection.topic.requirements,
    status: selection.status
  } satisfies Topic;
});

export const lockedTopic = computed(() => {
  const reservation = demoState.mine?.reservation;
  if (!reservation) return null;
  return uiTopics.value.find((item) => item.id === reservation.topic_id) || null;
});

export const selectedTopicId = computed(() => demoState.mine?.selection?.topic_id || 0);
export const lockedTopicId = computed(() => demoState.mine?.reservation?.topic_id || 0);

function parseReservationExpiresMs(value: string | undefined) {
  if (!value) return 0;
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/.test(value);
  return new Date(hasTimezone ? value : `${value}Z`).getTime();
}

export const lockEnd = computed(() => {
  const expiresAt = demoState.mine?.reservation?.expires_at;
  return parseReservationExpiresMs(expiresAt);
});

export function isLockActive() {
  return Boolean(demoState.mine?.reservation && !demoState.mine.selection && lockEnd.value > demoState.now);
}

export async function loadStudentSnapshot() {
  demoState.loading = true;
  demoState.error = '';
  try {
    const [mine, topics] = await Promise.all([fetchStudentMine(), fetchStudentTopics()]);
    demoState.mine = mine;
    demoState.topics = topics;
  } catch (error) {
    demoState.error = error instanceof Error ? error.message : '加载学生端数据失败';
    throw error;
  } finally {
    demoState.loading = false;
  }
}

export function startClock() {
  if (typeof window === 'undefined') return;
  window.setInterval(() => {
    demoState.now = Date.now();
  }, 1000);
}

export function setMajor(name: string) {
  if (selectedTopicId.value || isLockActive()) return false;
  demoState.major = name;
  persistStage();
  return true;
}

export function enterTopicStage() {
  if (!demoState.major) return false;
  demoState.stage = 'topics';
  persistStage();
  return true;
}

export function backToMajorStage() {
  if (isLockActive() || selectedTopicId.value) return false;
  demoState.stage = 'major';
  persistStage();
  return true;
}

export async function lockTopic(topic: Topic) {
  if (selectedTopicId.value || isLockActive() || topic.left <= 0) return false;
  await createReservation(topic.id);
  await loadStudentSnapshot();
  return true;
}

export async function confirmSelection() {
  const reservationId = demoState.mine?.reservation?.id;
  if (!reservationId || !isLockActive()) return false;
  await confirmReservation(reservationId);
  await loadStudentSnapshot();
  return true;
}

export async function releaseLock() {
  const reservationId = demoState.mine?.reservation?.id;
  if (!reservationId || !isLockActive()) return false;
  await releaseReservation(reservationId);
  await loadStudentSnapshot();
  return true;
}

export async function cancelSelection() {
  const selectionId = demoState.mine?.selection?.id;
  if (!selectionId) return false;
  await cancelStudentSelection(selectionId);
  await loadStudentSnapshot();
  return true;
}

export function topicMajorTags(topic: Topic) {
  const majorText = String(topic.major || '不限专业');
  const knownTags = extractKnownMajorTags(majorText);
  if (knownTags.length) return knownTags;
  const tags = majorText
    .split(/[+、，,；;/\s]+/)
    .map(normalizeMajorDirection)
    .filter(Boolean);
  return [...new Set(tags)];
}

function extractKnownMajorTags(value: string) {
  const compact = String(value || '').replace(/\s+/g, '');
  if (!compact) return [];
  if (compact.includes('不限')) return ['不限专业'];
  const tags: string[] = [];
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
}

function normalizeMajorDirection(value: string) {
  const text = String(value || '').trim();
  const compact = text.replace(/\s+/g, '');
  if (!compact) return '';
  if (compact.includes('不限')) return '不限专业';
  if (compact.includes('专升本') && (compact.includes('信息安全') || compact.includes('信安'))) return '信息安全（含专升本）';
  if (compact.includes('数据科学') || compact.includes('大数据')) return '数据科学与大数据技术';
  if (compact.includes('网络安全') || compact.includes('网安')) return '网络安全与执法';
  if (compact.includes('信息安全') || compact.includes('信安')) return '信息安全';
  return text;
}

function topicMatchesSelectedMajor(selected: string, major: string) {
  if (!selected) return false;
  if (selected === '信息安全') return major === '信息安全' || major === '信息安全（含专升本）';
  if (selected === '不限专业') return major === '不限专业';
  return major === selected;
}

export function topicMatchesMajor(topic: Topic) {
  const selected = normalizeMajorDirection(demoState.major);
  const majors = topicMajorTags(topic);
  return majors.some((major) => topicMatchesSelectedMajor(selected, major));
}

export function visibleTopics() {
  const keyword = demoState.search.trim().toLowerCase();
  const list = uiTopics.value.filter((topic) => {
    const matchMajor = topicMatchesMajor(topic);
    const matchSearch = !keyword || `${topic.title}${topic.type}${topic.major}`.toLowerCase().includes(keyword);
    const matchFilter =
      demoState.filter === 'all' ||
      (demoState.filter === 'available' && topic.left > 0) ||
      (demoState.filter === 'fixed' && topic.type === '固定题') ||
      (demoState.filter === 'custom' && topic.type === '自拟题');
    return matchMajor && matchSearch && matchFilter;
  });
  const sorted = [...list];
  if (demoState.sort === 'quota') {
    sorted.sort((a, b) => b.left - a.left || a.id - b.id);
  } else {
    sorted.sort((a, b) => a.id - b.id);
  }
  return sorted;
}
