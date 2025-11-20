
const { createApp, reactive, onMounted } = Vue;

createApp({
  setup() {
    /* central state */
    const s = reactive({
      page:  'login',                               
      token: localStorage.getItem('token') || '',
      role:  localStorage.getItem('role')  || '',
      email: localStorage.getItem('email') || '',

      /* authentication form and errors */
      formEmail:'', formPass:'', errorMsg:'',

      /* userdashboard */
      subjects:[], chapters:[], quizzes:[], questions:[],
      answers:{}, score:null, currentQuizId:null,
      timer:null, timeLeft:0,
      chart:null, scoreData:[],

      /* admin dashboard selections */
      aSubjects:[], aChapters:[], aQuizzes:[], aQuestions:[],
      selSub:null, selChap:null, selQuiz:null,
      users:[]
    });

    /* axios helper */
    const api = axios.create({ baseURL:'/api' });
    api.interceptors.request.use(cfg=>{
      if(s.token) cfg.headers.Authorization=`Bearer ${s.token}`;
      return cfg;
    });

    /* navbar login/logout */
    const updateNavbar = ()=>{
      const nav=document.getElementById('nav-user');
      if(!nav) return;
      nav.innerHTML = s.token
        ? `<a class="nav-link" href="#" onclick="logout()">Logout (${s.email})</a>`
        : '';
    };
    window.logout = ()=>{ logout(); }; 

    /* authentication flow */
    const clearErr = ()=> s.errorMsg='';
    const login = async()=>{
      clearErr();
      try{
        const {data}=await api.post('/login',{email:s.formEmail,password:s.formPass});
        Object.assign(s,{
          token:data.access_token, role:data.role, email:s.formEmail
        });
        ['token','role','email'].forEach(k=>localStorage.setItem(k,s[k]));
        s.page = (s.role==='admin') ? 'admin' : 'dashboard';
        updateNavbar();
        if(s.page==='dashboard'){ loadSubjects(); loadScores(); }
        else { adminLoadSubjects(); adminLoadUsers(); }
      }catch(e){ s.errorMsg = e.response?.data?.msg || 'Login failed'; }
    };
    const register = async()=>{
      clearErr();
      try{
        await api.post('/register',{email:s.formEmail,password:s.formPass});
        alert('Registered! Please login.'); s.page='login';
      }catch(e){ s.errorMsg = e.response?.data?.msg || 'Registration failed'; }
    };
    const logout = ()=>{
      ['token','role','email'].forEach(k=>localStorage.removeItem(k));
      location.reload();      // full reset
    };

    /* user dashboard helpers  */
    const cancelTimer=()=>{ if(s.timer){ clearInterval(s.timer); s.timer=null; } };
    const startTimer=secs=>{
      cancelTimer(); s.timeLeft=secs;
      if(secs<=0) return;
      s.timer=setInterval(()=>{ if(--s.timeLeft===0){ cancelTimer(); submitQuiz(); }},1000);
    };
    const destroyChart=()=>{ if(s.chart){ s.chart.destroy(); s.chart=null; } };

    /* user loaders */
    const loadSubjects=async()=>{ const {data}=await api.get('/subjects');
      Object.assign(s,{subjects:data,chapters:[],quizzes:[],questions:[],score:null,currentQuizId:null}); };
    const loadChapters=async sid=>{ const {data}=await api.get(`/subjects/${sid}/chapters`);
      s.chapters=data; s.quizzes=[]; s.questions=[]; s.score=null; cancelTimer(); };
    const loadQuizzes =async cid=>{ const {data}=await api.get(`/chapters/${cid}/quizzes`);
      s.quizzes=data; s.questions=[]; s.score=null; cancelTimer(); };
    const loadQuestions=async qid=>{ const {data}=await api.get(`/quizzes/${qid}/questions`);
      s.questions=data; s.answers={}; s.score=null; s.currentQuizId=qid;
      const q=s.quizzes.find(z=>z.id===qid); startTimer(q?q.duration:0); };

    const submitQuiz=async()=>{
      if(!s.currentQuizId) return;
      const {data}=await api.post(`/quizzes/${s.currentQuizId}/submit`,s.answers);
      s.score=`${data.score}/${data.total}`; cancelTimer(); s.timeLeft=0; loadScores();
    };
    const exportCSV=async()=>{ await api.post('/export'); alert('Export queued – see backend console.'); };

    const loadScores=async()=>{
      if(!s.token) return;
      const {data}=await api.get('/scores'); s.scoreData=data;
      if(!data.length){ destroyChart(); return; }
      if(!s.chart){
        const ctx=document.getElementById('ctxScores').getContext('2d');
        s.chart=new Chart(ctx,{type:'line',
          data:{labels:data.map(r=>r.date.slice(0,10)),
                datasets:[{label:'Scores',data:data.map(r=>r.score)}]},
          options:{responsive:true,plugins:{legend:{display:false}}}});
      }else{
        s.chart.data.labels=data.map(r=>r.date.slice(0,10));
        s.chart.data.datasets[0].data=data.map(r=>r.score); s.chart.update();
      }
    };

    /*  admin dashboard helpers */
    const adminLoadSubjects=async()=>{
      const {data}=await api.get('/admin/subjects');
      s.aSubjects=data; s.selSub=s.selChap=s.selQuiz=null;
      s.aChapters=[]; s.aQuizzes=[]; s.aQuestions=[];
    };
    const adminSelectSubject=async sub=>{
      s.selSub=sub;
      const {data}=await api.get(`/admin/chapters?subject_id=${sub.id}`);
      s.aChapters=data; s.selChap=s.selQuiz=null; s.aQuizzes=[]; s.aQuestions=[];
    };
    const adminSelectChapter=async chap=>{
      s.selChap=chap;
      const {data}=await api.get(`/admin/quizzes?chapter_id=${chap.id}`);
      s.aQuizzes=data; s.selQuiz=null; s.aQuestions=[];
    };
    const adminSelectQuiz=async qz=>{
      s.selQuiz=qz;
      const {data}=await api.get(`/admin/questions?quiz_id=${qz.id}`);
      s.aQuestions=data;
    };

    /* CRUD helpers */
    const adminAddSubject=async()=>{
      const name=prompt('New subject name:'); if(!name) return;
      const desc=prompt('Description (optional):')||'';
      await api.post('/admin/subjects',{name,description:desc}); adminLoadSubjects();
    };
    const adminDelSubject=async id=>{
      if(!confirm('Delete subject?')) return;
      await api.delete(`/admin/subjects/${id}`); adminLoadSubjects();
    };
    const adminAddChapter=async()=>{
      if(!s.selSub) return alert('Select a subject first.');
      const name=prompt('Chapter name:'); if(!name) return;
      await api.post('/admin/chapters',{subject_id:s.selSub.id,name});
      adminSelectSubject(s.selSub);
    };
    const adminDelChapter=async id=>{
      if(!confirm('Delete chapter?')) return;
      await api.delete(`/admin/chapters/${id}`); adminSelectSubject(s.selSub);
    };
    const adminAddQuiz=async()=>{
      if(!s.selChap) return alert('Select a chapter first.');
      const date=prompt('Quiz date (YYYY-MM-DD):'); if(!date) return;
      const dur=parseInt(prompt('Duration in seconds:'),10)||900;
      await api.post('/admin/quizzes',{chapter_id:s.selChap.id,
                                       date_of_quiz:date,duration_secs:dur});
      adminSelectChapter(s.selChap);
    };
    const adminDelQuiz=async id=>{
      if(!confirm('Delete quiz?')) return;
      await api.delete(`/admin/quizzes/${id}`); adminSelectChapter(s.selChap);
    };
    const adminAddQuestion=async()=>{
      if(!s.selQuiz) return alert('Select a quiz first.');
      const stmt=prompt('Question text:'); if(!stmt) return;
      const a=prompt('Option a:'), b=prompt('Option b:'), c=prompt('Option c:'), d=prompt('Option d:');
      const correct=prompt('Correct option (a/b/c/d):','a');
      await api.post('/admin/questions',{quiz_id:s.selQuiz.id,
        statement:stmt,opt_a:a,opt_b:b,opt_c:c,opt_d:d,correct_opt:correct});
      adminSelectQuiz(s.selQuiz);
    };

    /* user list and delete */
    const adminLoadUsers = async()=>{
      const {data}=await api.get('/admin/search?type=user&q=');
      s.users=data;
    };
    const adminDelUser = async id=>{
      if(!confirm('Delete this user and all their quiz history?')) return;
      await api.delete(`/admin/users/${id}`); adminLoadUsers();
    };

    const adminCSVExport=async()=>{
      await api.post('/admin/export'); alert('Admin CSV export queued – backend console.'); };

    /* __init__ */
    onMounted(()=>{
      updateNavbar();
      if(s.token){
        s.page = (s.role==='admin') ? 'admin' : 'dashboard';
        if(s.page==='dashboard'){ loadSubjects(); loadScores(); }
        else { adminLoadSubjects(); adminLoadUsers(); }
      }
    });

    /* return to template */
    return {
      /* state alias */ s,
      /* authentication */ login, register, logout,
      /* user flows */
      loadSubjects, loadChapters, loadQuizzes, loadQuestions,
      submitQuiz, exportCSV,
      /* admin flows */
      adminLoadSubjects, adminSelectSubject, adminSelectChapter, adminSelectQuiz,
      adminAddSubject, adminDelSubject,
      adminAddChapter, adminDelChapter,
      adminAddQuiz, adminDelQuiz,
      adminAddQuestion,
      adminLoadUsers, adminDelUser,
      adminCSVExport
    };
  },

  /* templates */
  template: `
<!-- AUTH -->
<div v-if="s.page==='login'||s.page==='register'" class="mx-auto" style="max-width:380px">
  <h3 class="text-center mb-3">{{ s.page==='login'?'Login':'Register' }}</h3>
  <div v-if="s.errorMsg" class="alert alert-danger py-2">{{ s.errorMsg }}</div>
  <div class="mb-2"><label>Email</label><input v-model="s.formEmail" type="email"
       class="form-control" @input="s.errorMsg=''"></div>
  <div class="mb-2"><label>Password</label><input v-model="s.formPass" type="password"
       class="form-control" @input="s.errorMsg=''"></div>
  <button class="btn btn-primary w-100 mb-2"
          @click="s.page==='login'?login():register()">
    {{ s.page==='login' ? 'Login' : 'Register' }}
  </button>
  <p class="text-center">
    <a href="#" @click.prevent="s.page=s.page==='login'?'register':'login'; s.errorMsg=''">
      {{ s.page==='login' ? 'Need an account? Register' : 'Have an account? Login' }}
    </a>
  </p>
</div>

<!-- USER DASHBOARD -->
<div v-else-if="s.page==='dashboard'">
  <div class="d-flex justify-content-between align-items-center mb-3">
    <h5 class="m-0">Welcome, {{ s.email }}</h5>
    <div>
      <button class="btn btn-outline-secondary btn-sm me-2" @click="exportCSV">CSV Export</button>
      <button class="btn btn-outline-secondary btn-sm" @click="logout">Logout</button>
    </div>
  </div>

  <div class="row">
    <!-- subjects -->
    <div class="col-md-4">
      <h6>Subjects</h6>
      <ul class="list-group">
        <li v-for="sub in s.subjects" :key="sub.id"
            class="list-group-item" style="cursor:pointer"
            @click="loadChapters(sub.id)">{{ sub.name }}</li>
      </ul>
    </div>
    <!-- chapters -->
    <div class="col-md-4" v-if="s.chapters.length">
      <h6>Chapters</h6>
      <ul class="list-group">
        <li v-for="c in s.chapters" :key="c.id"
            class="list-group-item" style="cursor:pointer"
            @click="loadQuizzes(c.id)">{{ c.name }}</li>
      </ul>
    </div>
    <!-- quizzes -->
    <div class="col-md-4" v-if="s.quizzes.length">
      <h6>Quizzes</h6>
      <ul class="list-group">
        <li v-for="q in s.quizzes" :key="q.id"
            class="list-group-item" style="cursor:pointer"
            @click="loadQuestions(q.id)">{{ q.date }}</li>
      </ul>
    </div>
  </div>

  <!-- quiz -->
  <div v-if="s.questions.length">
    <hr><h6>Questions</h6>
    <p v-if="s.timeLeft">Time left: {{ s.timeLeft }} s</p>
    <div v-for="q in s.questions" :key="q.id" class="mb-3">
      <strong>{{ q.statement }}</strong>
      <div v-for="(val,k) in q.options" :key="k" class="form-check">
        <input class="form-check-input" type="radio" :name="'q'+q.id"
               :value="k" v-model="s.answers[q.id]">
        <label class="form-check-label">{{ k }}) {{ val }}</label>
      </div>
    </div>
    <button class="btn btn-success" @click="submitQuiz">Submit</button>
    <span v-if="s.score" class="ms-3 fw-bold">Score: {{ s.score }}</span>
  </div>

  <!-- chart -->
  <div v-if="s.scoreData.length" class="mt-4">
    <h6>Score History</h6><canvas id="ctxScores"></canvas>
  </div>
</div>

<!-- ADMIN DASHBOARD -->
<div v-else>
  <div class="d-flex justify-content-between align-items-center mb-3">
    <h5 class="m-0">Admin Dashboard — {{ s.email }}</h5>
    <div>
      <button class="btn btn-outline-secondary btn-sm me-2" @click="adminCSVExport">CSV Export</button>
      <button class="btn btn-outline-secondary btn-sm" @click="logout">Logout</button>
    </div>
  </div>

  <div class="row">
    <!-- SUBJECTS -->
    <div class="col-md-3">
      <h6>Subjects</h6>
      <ul class="list-group small">
        <li v-for="sub in s.aSubjects" :key="sub.id"
            class="list-group-item d-flex justify-content-between"
            :class="{'active': s.selSub && s.selSub.id===sub.id}"
            style="cursor:pointer" @click="adminSelectSubject(sub)">
          <span>{{ sub.name }}</span>
          <button class="btn-close btn-sm" @click.stop="adminDelSubject(sub.id)"></button>
        </li>
      </ul>
      <button class="btn btn-sm btn-primary mt-2" @click="adminAddSubject">+ Add Subject</button>
    </div>

    <!-- CHAPTERS -->
    <div class="col-md-3" v-if="s.selSub">
      <h6>Chapters</h6>
      <ul class="list-group small">
        <li v-for="chap in s.aChapters" :key="chap.id"
            class="list-group-item d-flex justify-content-between"
            :class="{'active': s.selChap && s.selChap.id===chap.id}"
            style="cursor:pointer" @click="adminSelectChapter(chap)">
          <span>{{ chap.name }}</span>
          <button class="btn-close btn-sm" @click.stop="adminDelChapter(chap.id)"></button>
        </li>
      </ul>
      <button class="btn btn-sm btn-primary mt-2" @click="adminAddChapter">+ Add Chapter</button>
    </div>

    <!-- QUIZZES -->
    <div class="col-md-3" v-if="s.selChap">
      <h6>Quizzes</h6>
      <ul class="list-group small">
        <li v-for="qz in s.aQuizzes" :key="qz.id"
            class="list-group-item d-flex justify-content-between"
            :class="{'active': s.selQuiz && s.selQuiz.id===qz.id}"
            style="cursor:pointer" @click="adminSelectQuiz(qz)">
          <span>{{ qz.date }}</span>
          <button class="btn-close btn-sm" @click.stop="adminDelQuiz(qz.id)"></button>
        </li>
      </ul>
      <button class="btn btn-sm btn-primary mt-2" @click="adminAddQuiz">+ Add Quiz</button>
    </div>

    <!-- QUESTIONS -->
    <div class="col-md-3" v-if="s.selQuiz">
      <h6>Questions</h6>
      <ul class="list-group small">
        <li v-for="qu in s.aQuestions" :key="qu.id" class="list-group-item">
          {{ qu.statement.slice(0,40) }}…
        </li>
      </ul>
      <button class="btn btn-sm btn-primary mt-2" @click="adminAddQuestion">+ Add Question</button>
    </div>
  </div>

  <!-- USERS LIST -->
<div class="mt-4">
  <h6>All Users</h6>
  <ul class="list-group small">
    <li v-for="u in s.users" :key="u.id"
        class="list-group-item d-flex justify-content-between align-items-center">
      <span>{{ u.email }}</span>
      <!-- show delete button only if not the admin account -->
      <button v-if="u.email !== 'admin'"
              class="btn-close btn-sm"
              @click="adminDelUser(u.id)"></button>
    </li>
  </ul>
</div>`
}).mount('#app');
