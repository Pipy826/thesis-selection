export type ActivityStatus = 'not_started' | 'ongoing' | 'paused' | 'ended';
export type TopicFilter = 'all' | 'available' | 'fixed' | 'custom';
export type TopicSort = 'default' | 'quota';

export interface Activity {
  title: string;
  school: string;
  openAt: string;
  deadline: string;
  status: ActivityStatus;
  progress: number;
}

export interface MajorOption {
  name: string;
  description: string;
}

export interface StudentProfile {
  name: string;
  studentNo: string;
  college: string;
  major: string;
  grade: string;
}

export interface Topic {
  id: number;
  title: string;
  type: '固定题' | '自拟题';
  major: string;
  cap: number;
  left: number;
  topicNo?: string;
  teacherName?: string;
  teacherDepartment?: string;
  intro?: string;
  requirements?: string;
  status?: string;
}
