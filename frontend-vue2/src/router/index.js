import Vue from 'vue';
import Router from 'vue-router';
import StudentTopics from '../views/student/StudentTopics.vue';
import StudentMine from '../views/student/StudentMine.vue';
import AdminHome from '../views/admin/AdminHome.vue';
import AdminResults from '../views/admin/AdminResults.vue';
import AdminStudentProgress from '../views/admin/AdminStudentProgress.vue';
import Login from '../views/Login.vue';

Vue.use(Router);

const router = new Router({
  routes: [
    { path: '/', redirect: '/student/topics' },
    { path: '/login', name: 'login', component: Login },
    { path: '/student/topics', name: 'student-topics', component: StudentTopics, meta: { role: 'student' } },
    { path: '/student/mine', name: 'student-mine', component: StudentMine, meta: { role: 'student' } },
    { path: '/admin', name: 'admin-home', component: AdminHome, meta: { role: 'admin' } },
    { path: '/admin/student-progress', name: 'admin-student-progress', component: AdminStudentProgress, meta: { role: 'admin' } },
    { path: '/admin/results', name: 'admin-results', component: AdminResults, meta: { role: 'admin' } }
  ]

});

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('auth_token');
  const user = JSON.parse(localStorage.getItem('auth_user') || 'null');
  if (to.name === 'login') {
    if (!token || !user) {
      next();
      return;
    }
    next(user.role === 'admin' ? { name: 'admin-home' } : { name: 'student-topics' });
    return;
  }
  if (!to.meta.role) {
    next();
    return;
  }
  if (!token || !user) {
    next({ name: 'login' });
    return;
  }
  if (user.role !== to.meta.role) {
    next(user.role === 'admin' ? { name: 'admin-home' } : { name: 'student-topics' });
    return;
  }
  next();
});

export default router;
