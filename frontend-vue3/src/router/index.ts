import { createRouter, createWebHistory } from 'vue-router';
import StudentShell from '@/layouts/StudentShell.vue';
import SelectView from '@/views/SelectView.vue';
import MineView from '@/views/MineView.vue';
import LoginView from '@/views/LoginView.vue';
import { getStoredToken } from '@/api/auth';

const router = createRouter({
  history: createWebHistory('/desktop/'),
  routes: [
    { path: '/', redirect: '/student/select' },
    { path: '/login', name: 'login', component: LoginView, meta: { title: '登录' } },
    {
      path: '/student',
      component: StudentShell,
      meta: { requiresAuth: true },
      children: [
        { path: '', redirect: 'select' },
        { path: 'select', name: 'student-select', component: SelectView, meta: { title: '毕业论文选题' } },
        { path: 'mine', name: 'student-mine', component: MineView, meta: { title: '我的选题' } }
      ]
    },
    { path: '/:pathMatch(.*)*', redirect: '/student/select' }
  ]
});

router.beforeEach((to) => {
  const token = getStoredToken();
  if (to.meta.requiresAuth && !token) {
    return { path: '/login', query: { redirect: to.fullPath } };
  }
  if (to.name === 'login' && token) {
    return '/student/select';
  }
  return true;
});

router.afterEach((to) => {
  const title = typeof to.meta.title === 'string' ? to.meta.title : '毕业论文选题平台';
  document.title = `${title} - Vue 3`;
});

export default router;
