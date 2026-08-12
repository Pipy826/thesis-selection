<template>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <School />
        </div>
        <div>
          <div class="brand-title">学生综合信息服务平台</div>
          <div class="brand-sub">毕业论文选题子模块</div>
        </div>
      </div>

      <div class="side-label">毕业论文选题</div>
      <nav class="nav">
        <RouterLink class="nav-item" :class="{ active: route.name === 'student-select' }" to="/student/select">
          <span class="nav-icon"><Tickets /></span>
          <span class="nav-label">选题</span>
        </RouterLink>
        <RouterLink class="nav-item" :class="{ active: route.name === 'student-mine' }" to="/student/mine">
          <span class="nav-icon"><DocumentChecked /></span>
          <span class="nav-label">我的选题</span>
        </RouterLink>
      </nav>

      <div class="side-spacer"></div>
      <el-dropdown trigger="click" placement="top-start" popper-class="side-user-popper" @command="handleUserCommand">
        <button type="button" class="side-user side-user-trigger">
          <div class="avatar"><UserFilled /></div>
          <div class="user-txt">
            <b>{{ profileName }}</b>
            <small>{{ profileNo }} · 学生</small>
          </div>
          <el-icon class="side-user-arrow"><ArrowDown /></el-icon>
        </button>
        <template #dropdown>
          <el-dropdown-menu class="side-user-menu">
            <el-dropdown-item command="profile">
              <el-icon><User /></el-icon>
              <span>个人资料</span>
            </el-dropdown-item>
            <el-dropdown-item command="logout" divided>
              <el-icon><SwitchButton /></el-icon>
              <span>退出登录</span>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </aside>

    <main class="main">
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { ArrowDown, DocumentChecked, School, SwitchButton, Tickets, User, UserFilled } from '@element-plus/icons-vue';
import { studentProfile } from '@/data/demo';
import { demoState as demo } from '@/store/demo';
import { clearAuth, getStoredUser } from '@/api/auth';

const route = useRoute();
const router = useRouter();
const storedUser = computed(() => getStoredUser());

const profileName = computed(() => demo.mine?.student?.name || storedUser.value?.display_name || studentProfile.name);
const profileNo = computed(() => demo.mine?.student?.student_no || storedUser.value?.username || studentProfile.studentNo);

function handleUserCommand(command: string) {
  if (command === 'profile') {
    router.push('/student/mine');
    return;
  }
  if (command === 'logout') {
    logout();
  }
}

async function logout() {
  try {
    await ElMessageBox.confirm('确认退出桌面端学生登录？', '退出登录', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning'
    });
    clearAuth();
    ElMessage.success('已退出登录');
    router.replace('/login');
  } catch {
    // 取消即忽略
  }
}
</script>
