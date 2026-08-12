import { request } from './http';

export interface StudentTopicDto {
  id: number;
  topic_no: string;
  title: string;
  teacher_name: string;
  teacher_department: string;
  topic_type: string;
  major_code: string;
  major_name: string;
  capacity: number;
  selected_count: number;
  locked_count: number;
  remaining: number;
  intro: string;
  requirements: string;
  status: string;
}

export interface TopicReservationDto {
  id: number;
  topic_id: number;
  status: string;
  expires_at: string;
  custom_title: string;
}

export interface StudentActivityDto {
  id: number;
  code: string;
  name: string;
  grade: string;
  status: string;
  open_at: string;
  close_at: string;
  lock_minutes: number;
  description: string;
  phase: string;
}

export interface StudentProfileDto {
  id: number;
  student_no: string;
  name: string;
  major_code: string;
  major_name: string;
  grade: string;
}

export interface StudentSelectionDto {
  id: number;
  topic_id: number;
  status: string;
  confirmed_at: string;
  custom_title: string;
  topic: {
    id: number;
    topic_no: string;
    title: string;
    teacher_name: string;
    teacher_department: string;
    major_name: string;
    topic_type: string;
    intro: string;
    requirements: string;
    custom_title: string;
  };
}

export interface StudentMineDto {
  activity: StudentActivityDto | null;
  student: StudentProfileDto | null;
  selection: StudentSelectionDto | null;
  reservation: TopicReservationDto | null;
}

export function fetchStudentTopics() {
  return request<StudentTopicDto[]>('/student/topics');
}

export function fetchStudentMine() {
  return request<StudentMineDto>('/student/mine');
}

export function createReservation(topicId: number) {
  return request<TopicReservationDto>('/student/reservations', {
    method: 'POST',
    json: { topic_id: topicId }
  });
}

export function releaseReservation(reservationId: number) {
  return request<{ ok: boolean }>(`/student/reservations/${reservationId}/release`, {
    method: 'POST'
  });
}

export function confirmReservation(reservationId: number, customTitle = '') {
  return request<{ selection_id: number; topic_id: number; status: string }>('/student/confirm', {
    method: 'POST',
    json: { reservation_id: reservationId, custom_title: customTitle }
  });
}

export function cancelStudentSelection(selectionId: number, reason = '学生自行取消') {
  return request<{ ok: boolean }>(`/student/selections/${selectionId}/cancel`, {
    method: 'POST',
    json: { reason }
  });
}
