import http from './http';

export function fetchActivities() {
  return http.get('/admin/activities');

}

export function createActivity(payload) {
  return http.post('/admin/activities', payload);
}

export function updateActivity(activityId, payload) {
  return http.put(`/admin/activities/${activityId}`, payload);
}

export function fetchTopics(activityId) {
  const params = activityId ? { activity_id: activityId } : {};
  return http.get('/admin/topics', { params });
}

export function createTopic(payload) {
  return http.post('/admin/topics', payload);
}

export function importTopics(activityId, file) {
  return http.post(`/admin/activities/${activityId}/topics/import`, file, {
    headers: { 'Content-Type': 'application/octet-stream' }
  });
}

export function updateTopic(topicId, payload) {
  return http.put(`/admin/topics/${topicId}`, payload);
}

export function deleteTopic(topicId) {
  return http.delete(`/admin/topics/${topicId}`);
}



export function deleteAllTopics(activityId) {
  return http.delete(`/admin/activities/${activityId}/topics`);
}

export function fetchActivityProgress(activityId) {
  return http.get(`/admin/activities/${activityId}/progress`);
}

export function fetchActivityHistory(activityId) {
  return http.get(`/admin/activities/${activityId}/history`);
}

export function publishActivity(activityId, reason) {
  return http.post(`/admin/activities/${activityId}/publish`, { reason });
}

export function pauseActivity(activityId, reason) {
  return http.post(`/admin/activities/${activityId}/pause`, { reason });
}

export function resumeActivity(activityId, reason) {
  return http.post(`/admin/activities/${activityId}/resume`, { reason });
}

export function endActivity(activityId, reason) {
  return http.post(`/admin/activities/${activityId}/end`, { reason });
}

export function fetchReservations(activityId) {
  const params = activityId ? { activity_id: activityId } : {};
  return http.get('/admin/reservations', { params });
}

export function fetchStudentProgress(activityId) {
  return http.get('/admin/students/progress', { params: { activity_id: activityId } });
}

export function releaseReservation(reservationId, reason) {
  return http.post(`/admin/reservations/${reservationId}/release`, { reason });
}

export function fetchSelections(activityId) {
  const params = activityId ? { activity_id: activityId } : {};
  return http.get('/admin/selections', { params });
}

export function cancelSelection(selectionId, reason) {
  return http.post(`/admin/selections/${selectionId}/cancel`, { reason });
}
