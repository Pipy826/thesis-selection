<template>
  <section id="minePage" class="page">
    <div class="mine-title">
      <h1>我的选题</h1>
    </div>

    <div v-if="!selectedTopic">
      <div class="empty-card">
        <div class="empty-icon"><Tickets /></div>
        <h3>你还没有完成毕业论文选题</h3>
        <p>{{ demo.mine?.reservation ? '当前存在临时锁定，请返回选题页确认。' : '可以返回选题页浏览并选择论文题目。' }}</p>
        <button class="btn primary" @click="backToSelect">返回选题</button>
      </div>
    </div>

    <div v-else class="mine-layout">
      <div>
        <div class="card success-card">
          <div class="success-icon"><CircleCheck /></div>
          <h2>选题成功</h2>
          <p>结果已保存，刷新或更换设备后仍可查看。</p>
        </div>

        <div class="card selection-card">
          <div class="selection-head">
            <div>
              <div class="small muted">当前选题</div>
              <h2>{{ selectedTopic.title }}</h2>
            </div>
            <span class="badge green">已选中</span>
          </div>
          <div class="info-list">
            <div class="info-row"><span>学号</span><b>{{ studentProfile.studentNo }}</b></div>
            <div class="info-row"><span>专业</span><b>{{ demo.mine?.student?.major_name || demo.major }}</b></div>
            <div class="info-row"><span>选题时间</span><b>{{ confirmedAt }}</b></div>
          </div>
        </div>

        <div class="card adjust-card">
          <h3>调整说明</h3>
          <p>如需更换题目，可先取消当前选题后重新选择；取消后原题目名额将释放。</p>
        </div>

        <div class="mine-actions">
          <button class="btn danger" @click="cancelSelectionAction">取消选题</button>
          <button class="btn primary" @click="backToSelect">返回题目列表</button>
        </div>
      </div>

      <aside class="card side-note">
        <h3>结果说明</h3>
        <p>“我的选题”只展示最终确认成功的选题结果。临时锁定状态仍在“选题”页面完成确认或释放，不作为最终选题结果展示。</p>
      </aside>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { CircleCheck, Tickets } from '@element-plus/icons-vue';
import { studentProfile } from '@/data/demo';
import { cancelSelection, demoState as demo, loadStudentSnapshot, selectedTopic } from '@/store/demo';

const router = useRouter();

const confirmedAt = computed(() => {
  const value = demo.mine?.selection?.confirmed_at;
  return value ? value.replace('T', ' ').slice(0, 19) : '';
});

function backToSelect() {
  router.push('/student/select');
}

async function cancelSelectionAction() {
  try {
    await ElMessageBox.confirm('取消后当前论文题目名额将释放，你需要重新返回题目列表完成选题。', '取消选题', {
      confirmButtonText: '确认取消',
      cancelButtonText: '再想想',
      type: 'warning'
    });
    if (await cancelSelection()) {
      ElMessage.success('已取消选题');
      router.push('/student/select');
    }
  } catch {
    // 取消即忽略
  }
}

onMounted(() => {
  loadStudentSnapshot().catch(() => {
    ElMessage.error(demo.error || '我的选题接口加载失败');
  });
});
</script>
