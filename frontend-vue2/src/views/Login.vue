<template>
  <div class="login-page">
    <section class="login-panel">
      <div class="login-brand">
        <span class="login-mark">论</span>
        <div>
          <h1>毕业论文选题平台</h1>
          <p>请使用学生或管理员账号登录</p>
        </div>
      </div>

      <div class="login-tabs">
        <button :class="{ active: role === 'student' }" @click="switchRole('student')">学生</button>
        <button :class="{ active: role === 'admin' }" @click="switchRole('admin')">管理员</button>
      </div>

      <el-form class="login-form" :model="form" @submit.native.prevent>
        <label class="login-label">账号</label>
        <el-input v-model="form.username" clearable size="medium" placeholder="请输入账号" />
        <label class="login-label">密码</label>
        <el-input v-model="form.password" show-password size="medium" placeholder="请输入密码" @keyup.enter.native="submit" />
        <button class="login-submit" :disabled="loading" @click="submit">{{ loading ? '登录中...' : '登录' }}</button>
      </el-form>

      <div class="login-demo">
        <span>本地测试账号</span>
        <b>{{ role === 'student' ? '20260001 / 123456' : 'admin / admin123' }}</b>
      </div>
    </section>
  </div>
</template>

<script>
import { mapActions } from 'vuex';

export default {
  name: 'Login',
  data() {
    return {
      role: 'student',
      loading: false,
      form: {
        username: '20260001',
        password: '123456'
      }
    };
  },
  methods: {
    ...mapActions(['login']),
    switchRole(role) {
      this.role = role;
      this.form.username = role === 'admin' ? 'admin' : '20260001';
      this.form.password = role === 'admin' ? 'admin123' : '123456';
    },
    async submit() {
      if (!this.form.username || !this.form.password) {
        this.$message.warning('请输入账号和密码');
        return;
      }
      this.loading = true;
      try {
        const user = await this.login(this.form);
        this.$message.success('登录成功');
        this.$router.replace(user.role === 'admin' ? { name: 'admin-home' } : { name: 'student-topics' });
      } catch (error) {
        this.$message.error(error.message);
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>
