<template>
  <main class="login-page">
    <section class="login-panel card">
      <div class="login-card">
        <div class="login-brand">
          <span class="login-mark"><School /></span>
          <div>
            <h1>学生综合信息服务平台</h1>
            <p>毕业论文选题子模块</p>
          </div>
        </div>

        <div class="login-card-head">
          <div>
            <h2>学生登录</h2>
            <p>使用统一账号进入毕业论文选题。</p>
          </div>
        </div>

        <form class="login-form" @submit.prevent="submit">
          <label class="login-label" for="username">账号</label>
          <input id="username" v-model.trim="form.username" class="login-input" autocomplete="username" placeholder="请输入学号" />

          <label class="login-label" for="password">密码</label>
          <input
            id="password"
            v-model="form.password"
            class="login-input"
            autocomplete="current-password"
            placeholder="请输入密码"
            type="password"
          />

          <button class="login-submit" :disabled="loading" type="submit">{{ loading ? '登录中...' : '登录' }}</button>
        </form>
      </div>
    </section>
  </main>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { School } from '@element-plus/icons-vue';
import { login, saveAuth } from '@/api/auth';

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const form = reactive({
  username: '',
  password: ''
});

async function submit() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入账号和密码');
    return;
  }
  loading.value = true;
  try {
    const result = await login(form);
    if (result.user.role !== 'student') {
      ElMessage.warning('该账号不能登录学生桌面端，请使用学生账号。');
      return;
    }
    saveAuth(result);
    ElMessage.success('登录成功');
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/student/select';
    router.replace(redirect);
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '登录失败');
  } finally {
    loading.value = false;
  }
}
</script>
