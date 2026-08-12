import Vue from 'vue';
import Vuex from 'vuex';
import { fetchMe, login } from '../api/auth';
import { cancelStudentSelection, confirmReservation, createReservation, fetchStudentMine, fetchStudentTopics, releaseReservation } from '../api/student';

Vue.use(Vuex);

export default new Vuex.Store({
  state: {
    topics: [],
    activity: null,
    studentProfile: null,
    currentReservation: null,
    currentSelection: null,
    token: localStorage.getItem('auth_token') || '',
    currentUser: JSON.parse(localStorage.getItem('auth_user') || 'null'),
    loading: false

  },
  mutations: {
    setTopics(state, topics) {
      state.topics = topics;
    },
    setActivity(state, activity) {
      state.activity = activity;
    },
    setStudentProfile(state, student) {
      state.studentProfile = student;
    },
    setReservation(state, reservation) {
      state.currentReservation = reservation;
    },
    setSelection(state, selection) {
      state.currentSelection = selection;
    },
    setAuth(state, { token, user }) {
      state.token = token;
      state.currentUser = user;
      localStorage.setItem('auth_token', token);
      localStorage.setItem('auth_user', JSON.stringify(user));
    },
    setCurrentUser(state, user) {
      state.currentUser = user;
      localStorage.setItem('auth_user', JSON.stringify(user));
    },
    clearAuth(state) {
      state.token = '';
      state.currentUser = null;
      state.activity = null;
      state.studentProfile = null;
      state.currentReservation = null;
      state.currentSelection = null;
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
    },
    setLoading(state, loading) {
      state.loading = loading;
    }

  },
  actions: {
    async login({ commit }, payload) {
      const data = await login(payload);
      commit('setAuth', { token: data.access_token, user: data.user });
      return data.user;
    },
    async loadCurrentUser({ commit }) {
      const user = await fetchMe();
      commit('setCurrentUser', user);
      return user;
    },
    logout({ commit }) {
      commit('clearAuth');
    },
    async loadTopics({ commit }) {
      commit('setLoading', true);
      try {
        commit('setTopics', await fetchStudentTopics());
      } finally {
        commit('setLoading', false);
      }
    },
    async loadStudentMine({ commit }) {
      const data = await fetchStudentMine();
      commit('setActivity', data.activity);
      commit('setStudentProfile', data.student);
      commit('setReservation', data.reservation);
      commit('setSelection', data.selection);
      return data;
    },
    async reserveTopic({ commit, dispatch }, topicId) {
      const reservation = await createReservation(topicId);
      commit('setReservation', reservation);
      await dispatch('loadTopics');
      return reservation;
    },
    async confirmCurrent({ state, commit, dispatch }, customTitle = '') {
      if (!state.currentReservation) {
        throw new Error('当前没有有效锁定');
      }
      const result = await confirmReservation(state.currentReservation.id, customTitle);
      commit('setReservation', null);
      await dispatch('loadStudentMine');
      await dispatch('loadTopics');
      return result;
   }
    ,
    async releaseCurrentReservation({ state, commit, dispatch }) {
      if (!state.currentReservation) {
        throw new Error('当前没有有效锁定');
      }
      await releaseReservation(state.currentReservation.id);
      commit('setReservation', null);
      await dispatch('loadStudentMine');
      await dispatch('loadTopics');
    },
    async cancelCurrentSelection({ state, commit, dispatch }, reason = '学生自行取消') {
      if (!state.currentSelection) {
        throw new Error('当前没有已确认选题');
      }
      await cancelStudentSelection(state.currentSelection.id, reason);
      commit('setSelection', null);
      await dispatch('loadStudentMine');
      await dispatch('loadTopics');
    }

  }

});
