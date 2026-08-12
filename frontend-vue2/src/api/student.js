import http from './http';

export function fetchStudentTopics() {
  return http.get('/student/topics');
}

export function createReservation(topicId) {
  return http.post('/student/reservations', { topic_id: topicId });
}

export function releaseReservation(reservationId) {
  return http.post(`/student/reservations/${reservationId}/release`);
}

export function confirmReservation(reservationId, customTitle = '') {
  return http.post('/student/confirm', { reservation_id: reservationId, custom_title: customTitle });
}

export function fetchStudentMine() {
  return http.get('/student/mine');
}

export function cancelStudentSelection(selectionId, reason = '学生自行取消') {
  return http.post(`/student/selections/${selectionId}/cancel`, { reason });
}
