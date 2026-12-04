<template>
  <div style="padding: 20px; font-family: sans-serif; max-width: 1200px; margin: auto;">
    
    <!-- ЭКРАН 1: ЛОГИН -->
    <div v-if="!token" style="max-width: 300px; margin: 50px auto; padding: 20px; border: 1px solid #ccc; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
      <h2>Вход в систему</h2>
      <input v-model="username" placeholder="Логин (admin)" style="width: 100%; padding: 8px; margin-bottom: 10px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px;" />
      <input v-model="password" type="password" placeholder="Пароль (admin12345)" style="width: 100%; padding: 8px; margin-bottom: 10px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px;" />
      <button @click="login" style="width: 100%; padding: 10px; background-color: #42b983; color: white; border: none; cursor: pointer; border-radius: 4px; font-size: 16px;">Войти</button>
      <p v-if="error" style="color: red; font-size: 14px;">{{ error }}</p>
    </div>

    <!-- ЭКРАН 2: ДАШБОРД -->
    <div v-else>
      <div style="display: flex; justify-content: space-between; border-bottom: 1px solid #eee; padding-bottom: 10px; margin-bottom: 20px; align-items: center;">
        <h2 style="margin: 0;">Управление регламентными работами</h2>
        <button @click="logout" style="padding: 6px 15px; cursor: pointer; border: 1px solid #ccc; background: white; border-radius: 4px;">Выйти</button>
      </div>

      <!-- Блок запуска -->
      <div style="border: 1px solid #ccc; padding: 15px; margin-bottom: 20px; border-radius: 8px; background: #f9f9f9; display: flex; align-items: center; gap: 20px; flex-wrap: wrap;">
        <div>
          <label>Год: 
            <select v-model="selectedYear" style="padding: 5px; font-size: 16px; border-radius: 4px; border: 1px solid #ccc;">
              <option value="2025">2025</option>
              <option value="2026">2026</option>
              <option value="2027">2027</option>
            </select>
          </label>
        </div>
        <div>
          <label>Месяц: 
            <select v-model="selectedMonth" style="padding: 5px; font-size: 16px; border-radius: 4px; border: 1px solid #ccc;">
              <option v-for="(name, index) in months" :key="index" :value="index + 1">{{ name }}</option>
            </select>
          </label>
        </div>
        <div style="display: flex; align-items: center; gap: 15px;">
          <button 
            @click="startRun" 
            :disabled="loading" 
            :style="{ 
              padding: '10px 20px', 
              background: '#007bff', 
              color: 'white', 
              border: 'none', 
              cursor: 'pointer', 
              fontSize: '16px', 
              borderRadius: '4px',
              opacity: loading ? 0.6 : 1 
            }"
          >
            {{ loading ? 'Идет подсчет...' : 'Запустить расчет' }}
          </button>
          <button @click="sendReport" style="padding: 10px 20px; background: #28a745; color: white; border: none; cursor: pointer; font-size: 16px; border-radius: 4px;">
            Отправить отчёт
          </button>
          
          <!-- Индикатор загрузки -->
          <div v-if="loading" style="display: flex; align-items: center; gap: 8px; color: #007bff; font-weight: bold;">
            <div style="width: 16px; height: 16px; border: 3px solid #f3f3f3; border-top: 3px solid #007bff; border-radius: 50%; animation: spin 1s linear infinite;"></div>
            <span>Пожалуйста, подождите...</span>
          </div>
        </div>
        <span v-if="runResult" :style="{ color: runResult.includes('Ошибка') ? 'red' : 'green', fontWeight: 'bold' }">{{ runResult }}</span>
      </div>

      <div style="display: flex; gap: 20px; align-items: flex-start;">
        <!-- Левая колонка: История запусков -->
        <div style="flex: 1; border: 1px solid #ccc; padding: 15px; border-radius: 8px; background: white;">
          <h3>История запусков</h3>
          <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14px;">
            <thead>
              <tr style="background: #f0f0f0;">
                <th style="padding: 8px; border-bottom: 1px solid #ddd;">ID</th>
                <th style="padding: 8px; border-bottom: 1px solid #ddd;">Период</th>
                <th style="padding: 8px; border-bottom: 1px solid #ddd;">Действие</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="run in runs" :key="run.id" style="border-bottom: 1px solid #eee;">
                <td style="padding: 8px;">{{ run.id }}</td>
                <td style="padding: 8px;">{{ run.period_year }}-{{ run.period_month }}</td>
                <td style="padding: 8px;">
                  <button @click="loadResults(run.id)" style="cursor: pointer; padding: 4px 8px; border: 1px solid #ccc; background: white; border-radius: 4px;">Посмотреть</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Правая колонка: Результаты (по клиентам) -->
        <div style="flex: 2; border: 1px solid #ccc; padding: 15px; border-radius: 8px; background: #fafafa;">
          <h3 v-if="currentRunId" style="margin-top: 0;">Результаты расчета (Запуск #{{ currentRunId }})</h3>
          <p v-else style="color: #666;">Нажмите "Посмотреть" в истории слева, чтобы загрузить результаты.</p>
          
          <div v-if="groupedSuggestions.length > 0">
            <div v-for="group in groupedSuggestions" :key="group.client_id" style="border: 1px solid #ddd; margin-bottom: 15px; padding: 15px; border-radius: 5px; background: white;">
              
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <h4 style="margin: 0; font-size: 16px;">{{ clients[group.client_id] || group.client_id }}</h4>
                <button 
                  @click="approveAll(group.client_id)" 
                  style="padding: 6px 12px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px; font-weight: 500;"
                >
                  Одобрить всё
                </button>
              </div>

              <table style="width: 100%; border-collapse: collapse; font-size: 14px;">
                <thead>
                  <tr style="background: #eee;">
                    <th style="padding: 8px; border-bottom: 1px solid #ddd; text-align: left;">Работа</th>
                    <th style="padding: 8px; border-bottom: 1px solid #ddd;">Часы</th>
                    <th style="padding: 8px; border-bottom: 1px solid #ddd;">Статус</th>
                    <th style="padding: 8px; border-bottom: 1px solid #ddd;">Действия</th>
                  </tr>
                </thead>
                <tbody>
                  <template v-for="s in group.items" :key="s.id">
                    
                    <!-- Основная строка -->
                    <tr style="border-bottom: 1px solid #eee;">
                      <td 
                        style="padding: 8px;" 
                        :style="{ cursor: s.source === 'LLM' ? 'pointer' : 'default' }"
                        @click="s.source === 'LLM' ? toggleDetails(s.id) : null"
                      >
                        <div style="display: flex; align-items: center; justify-content: space-between;">
                          <span>
                            {{ s.title }} 
                            <span v-if="s.source === 'LLM'" style="color: #8e44ad; font-size: 11px; font-weight: bold; margin-left: 5px;">[AI]</span>
                          </span>
                          <span v-if="s.source === 'LLM'" style="font-size: 10px; color: #999;">
                            {{ expandedRowId === s.id ? '▲' : '▼' }}
                          </span>
                        </div>
                      </td>
                      <td style="padding: 8px; text-align: center;">{{ s.estimated_hours }} ч</td>
                      <td style="padding: 8px; text-align: center;">
                        <span :style="{color: s.status === 'CREATED' ? 'blue' : (s.status === 'APPROVED' ? 'green' : (s.status === 'REJECTED' ? 'red' : 'orange'))}">
                          {{ translateStatus(s.status) }}
                        </span>
                      </td>
                      <td style="padding: 8px; white-space: nowrap; text-align: right;">
                        <button 
                          v-if="s.status === 'NEW'" 
                          @click="approve(s.id)" 
                          style="padding: 5px 10px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px; margin-right: 5px;"
                        >
                          Одобрить
                        </button>
                        <button 
                          v-if="s.status === 'NEW'" 
                          @click="reject(s.id)" 
                          style="padding: 5px 10px; background: #dc3545; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px; margin-right: 5px;"
                        >
                          Отклонить
                        </button>
                        <button 
                          v-if="s.status === 'APPROVED'" 
                          @click="createTask(s.id)" 
                          style="padding: 5px 10px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px;"
                        >
                          Создать в Redmine
                        </button>
                      </td>
                    </tr>

                    <!-- Выпадающая строка с обоснованием -->
                    <tr v-if="expandedRowId === s.id" style="background-color: #f8f9fa;">
                      <td colspan="4" style="padding: 10px; border-bottom: 1px solid #eee; font-size: 13px;">
                        <div style="margin-bottom: 5px;">
                          <strong>Описание:</strong> {{ s.description || 'Не указано' }}
                        </div>
                        <div>
                          <strong>Обоснование:</strong> <span style="color: #555; font-style: italic;">{{ s.reason || 'Не указано' }}</span>
                        </div>
                      </td>
                    </tr>

                  </template>
                </tbody>
              </table>
            </div>
          </div>
          <p v-else-if="currentRunId && groupedSuggestions.length === 0" style="color: #666;">В этом запуске предложений не найдено.</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue';
import api from './api';

const token = ref(localStorage.getItem('token'));
const username = ref('');
const password = ref('');
const error = ref('');
const runs = ref([]);
const loading = ref(false);
const runResult = ref('');
const currentRunId = ref(null);
const suggestions = ref([]);
const expandedRowId = ref(null);

const clients = ref({});

const toggleDetails = (id) => {
  expandedRowId.value = expandedRowId.value === id ? null : id;
};

const fetchClients = async () => {
  const res = await api.get('/api/runs/clients');
  const map = {};
  res.data.forEach(c => { map[c.id] = c.name; });
  clients.value = map;
};

onMounted(() => {
  if (token.value) {
    fetchRuns();
    fetchClients();
  }
});

// Выбор периода
const selectedYear = ref(2026);
const selectedMonth = ref(10);
const months = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'];

const groupedSuggestions = computed(() => {
  const groups = {};
  for (const s of suggestions.value) {
    if (!groups[s.client_id]) {
      groups[s.client_id] = { client_id: s.client_id, items: [] };
    }
    if (s && s.id) {
      groups[s.client_id].items.push(s);
    }
  }
  return Object.values(groups);
});

const translateStatus = (status) => {
  const map = {
    'NEW': 'Новое',
    'APPROVED': 'Одобрено',
    'REJECTED': 'Отклонено',
    'CREATED': 'Задача создана'
  };
  return map[status] || status;
};

const login = async () => {
  try {
    error.value = '';
    const formData = new URLSearchParams();
    formData.append('username', username.value);
    formData.append('password', password.value);
    const res = await api.post('/auth/login', formData, { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } });
    localStorage.setItem('token', res.data.access_token);
    token.value = res.data.access_token;
    fetchRuns();
    fetchClients();
  } catch (e) {
    error.value = 'Неверный логин или пароль';
  }
};

const logout = () => {
  localStorage.removeItem('token');
  token.value = null;
  runs.value = [];
  suggestions.value = [];
  currentRunId.value = null;
};

const fetchRuns = async () => {
  const res = await api.get('/api/runs');
  runs.value = res.data;
};

const startRun = async () => {
  loading.value = true;
  runResult.value = '';
  try {
    const res = await api.post('/api/runs', { 
      period_year: parseInt(selectedYear.value), 
      period_month: parseInt(selectedMonth.value) 
    });
    runResult.value = `Успех! Создано предложений: ${res.data.suggestions_created}`;
    fetchRuns();
  } catch (e) {
    runResult.value = 'Ошибка при запуске';
  } finally {
    loading.value = false;
  }
};

const loadResults = async (runId) => {
  currentRunId.value = runId;
  suggestions.value = [];
  try {
    const res = await api.get(`/api/suggestions?run_id=${runId}`);
    suggestions.value = res.data;
  } catch (e) {
    console.error('Ошибка загрузки предложений:', e);
    alert('Не удалось загрузить предложения. Проверьте консоль.');
  }
};

const approve = async (id) => {
  await api.post(`/api/suggestions/${id}/approve`);
  loadResults(currentRunId.value);
};

const reject = async (id) => {
  await api.post(`/api/suggestions/${id}/reject`);
  loadResults(currentRunId.value);
};

const createTask = async (id) => {
  await api.post(`/api/suggestions/${id}/create-task`);
  loadResults(currentRunId.value);
};

// Одобрение всех предложений клиента
const approveAll = async (clientId) => {
  const clientSuggestions = suggestions.value.filter(
    s => s.client_id === clientId && s.status === 'NEW'
  );
  
  if (clientSuggestions.length === 0) {
    alert('Нет новых предложений для одобрения');
    return;
  }
  
  try {
    for (const s of clientSuggestions) {
      await api.post(`/api/suggestions/${s.id}/approve`);
    }
    loadResults(currentRunId.value);
  } catch (e) {
    console.error('Ошибка при одобрении всех:', e);
    alert('Не удалось одобрить все предложения');
  }
};

const sendReport = async () => {
  try {
    const res = await api.get(`/api/send-report?period_year=${selectedYear.value}&period_month=${selectedMonth.value}`);
    if (res.data.status === 'sent') {
      alert('Отчёт успешно отправлен на почту!');
    } else {
      alert('Не удалось отправить отчёт. Проверьте настройки SMTP.');
    }
  } catch (e) {
    console.error('Ошибка отправки:', e);
    alert('Ошибка при отправке отчёта');
  }
};

onMounted(() => {
  if (token.value) fetchRuns();
});
</script>

<style>
@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>