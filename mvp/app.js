(() => {
  const DEFAULT_LOCAL_API = 'http://127.0.0.1:8000';
  const HISTORY_KEY = 'style-ai-history-v4';
  const JOB_ID_RE = /^[a-f0-9]{32}$/i;
  const MAX_POLL_DURATION_MS = 330000;
  const MAX_TRANSIENT_ERRORS = 4;

  const PLAN_TIER_META = {
    daily: { index: '01', zh: '日常升级', en: 'DAILY UPGRADE' },
    advance: { index: '02', zh: '气质进阶', en: 'STYLE ADVANCE' },
    breakthrough: { index: '03', zh: '潜力突破', en: 'BREAKTHROUGH' },
  };

  const GOAL_ZH = {
    clean: '变得干净清爽',
    mature: '变得成熟有气质',
    breakthrough: '明显改变现在的形象',
    discover: '帮我发现潜力',
  };

  const OBS_ID_ZH = {
    obs_1: '观察 01',
    obs_2: '观察 02',
    obs_3: '观察 03',
  };

  const FEASIBILITY_META = {
    ready_now: { label: '预计可直接尝试', cls: 'ready_now' },
    needs_growth: { label: '需先蓄发再剪', cls: 'needs_growth' },
    needs_confirmation: { label: '需到店确认发质/发长', cls: 'needs_confirmation' },
  };

  const BUDGET_ZH = {
    free: '零额外花费',
    low: '低成本优先',
    medium: '中等预算',
    high: '进阶投入',
    unknown: '按需评估',
  };

  const IMAGE_STATUS_COPY = {
    pending: ['排队准备中', '即将为你合成保留本人五官的效果图'],
    generating: ['正在生成效果图…', '保持你的面部轮廓，只调整发型、镜框与上衣'],
    checking: ['正在进行一致性检查…', '核验身份保持、镜框自然度与画面完整度'],
    retrying: ['正在优化重绘…', '检测到细节偏差，已自动重试提升自然度'],
    failed: ['效果图暂未生成', '下方诊断、组件拆解与理发师沟通卡仍可正常使用'],
    skipped: ['未开启效果图生成', '当前仅展示诊断、方案搭配与理发师沟通卡'],
    cancelled: ['已停止生成', '你已取消剩余效果图的生成任务'],
  };

  const BARBER_FIELDS = [
    { key: 'top', label: '顶部层次 · TOP' },
    { key: 'sides', label: '两侧收边 · SIDES' },
    { key: 'fringe', label: '前额与刘海 · FRINGE' },
    { key: 'back', label: '后部衔接 · BACK' },
    { key: 'styling', label: '日常打理 · STYLING' },
    { key: 'confirm', label: '到店前与理发师确认 · CONFIRM', full: true },
  ];

  const AI_DISCLAIMER = 'AI 模拟效果图仅供参考，用于展示改造方向；实际剪裁请结合真实发质与头型与理发师确认。';

  const DEMO_RESULT = {
    id: 'demo-preview',
    pipeline_version: 'v2',
    is_demo: true,
    is_mock: false,
    status: 'completed',
    stage: 'ready',
    progress: 100,
    goal: 'mature',
    cohort: 'unknown',
    created_at: Math.floor(Date.now() / 1000),
    completed_at: Math.floor(Date.now() / 1000),
    expires_at: null,
    error: null,
    original_image_url: './assets/hero_model.jpg',
    recommended_plan_id: 'advance',
    recommendation_reason: '结合你希望「变得成熟有气质」的目标，气质进阶方案通过纹理侧分、轻量钛框与藏青针织 Polo 形成完整联动，提升明确且适合通勤与约会。',
    diagnosis: {
      photo_quality: 'usable',
      wears_glasses: 'no',
      hair_length: 'medium',
      hair_texture: 'straight',
      hair_density: 'medium',
      summary: '你的眉眼轮廓清晰、发量基础良好，当前发型偏自然垂落，顶部层次与两侧收边略保守；适度打开额头比例并升级近脸上衣质感，整体精气神会明显提档。',
      observations: [
        {
          id: 'obs_1',
          observation: '当前顶部线条偏平顺，两侧边缘略显厚重，容易压低头顶视觉重心。',
          opportunity: '适度收干净耳周并做出轻纹理或自然侧分，可以明显拉升轮廓利落度。',
        },
        {
          id: 'obs_2',
          observation: '近脸领口偏休闲基础，对肩颈线条和成熟气质的支撑不够明显。',
          opportunity: '换成挺括翻领、针织 Polo 或衬衫外套结构，能立刻增加沉稳质感。',
        },
      ],
      strengths: [
        '眉眼辨识度清晰，露出部分额头后精气神提升很快',
        '现有中短发长度足够支撑多种日常与轻熟发型变化',
      ],
      limitations: ['示例报告演示：上传你自己的单人正面照，即可生成专属真实改造报告'],
    },
    plans: [
      {
        plan_id: 'daily',
        name: '清爽纹理微调',
        design_intent: '低打理门槛 · 立刻变干净的日常底盘',
        visual_intent: 'clean, natural and effortless',
        reason: '保留你原本的自然亲和感，只把两侧修干净并增加顶部轻纹理，配合重磅暖白圆领 T 恤，明天出门就能直接执行。',
        keywords: ['清爽', '低维护', '自然'],
        addresses: ['obs_1'],
        components: {
          hairstyle: 'textured_crop',
          eyewear: 'none',
          outfit: 'clean_white_crew_neck',
        },
        component_details: {
          hairstyle: {
            name: '自然纹理短碎发',
            tip: '顶部保留轻碎短层次，两侧自然收贴耳周，吹干后抓极少量哑光发泥即可。',
            palette: [],
          },
          eyewear: {
            name: '不戴眼镜',
            tip: '直接展现清晰眉眼优势，保持最清爽无负担的面部留白。',
            palette: [],
          },
          outfit: {
            name: '重磅纯白圆领 T 恤',
            tip: '重点挑领口罗纹厚实、肩线合体不松垮的版型，清爽提亮近脸气色。',
            palette: [
              { name: '暖白棉', hex: '#F6F5F0' },
              { name: '浅石灰', hex: '#D8D4CC' },
              { name: '深炭灰', hex: '#2B2B29' },
            ],
          },
        },
        feasibility: {
          status: 'ready_now',
          note: '当前可见发长已足够，理发店一次修剪即可直接达成。',
        },
        barber_card: {
          title: '自然纹理短碎发',
          top: '顶部保留自然碎剪层次，略去厚重感，吹干后能抓出轻空气纹理即可。',
          sides: '两侧及鬓角做干净渐薄贴合，不要剃得过白，与顶部自然过渡。',
          fringe: '前额修轻薄微碎短刘海，自然露出一小段眉骨线条，不厚重盖眉。',
          back: '后颈发际线修整利落，后脑勺保留轻微弧度承托头型。',
          styling: '洗完头逆毛流吹蓬顶区，抓极少量哑光发泥即可，耗时约 2 分钟。',
          confirm: ['请理发师先看两侧炸毛程度再定收薄幅度', '确认头顶发旋与自然发流方向'],
        },
        action_steps: [
          { order: 1, action: '带理发师沟通卡先完成两侧收边与顶部轻纹理修剪', budget_band: 'low' },
          { order: 2, action: '准备一件领口不易变形的重磅暖白圆领 T 恤', budget_band: 'low' },
          { order: 3, action: '配一盒低光泽哑光发泥，早晨花 2 分钟抓松顶区', budget_band: 'low' },
        ],
        image_status: 'ready',
        quality_status: 'passed',
        image_url: './assets/style_effortless.jpg',
        image_note: null,
        attempts: 1,
      },
      {
        plan_id: 'advance',
        name: '轻熟质感侧分',
        design_intent: '露额提气场 · 通勤与约会皆宜的质感进阶',
        visual_intent: 'refined, mature and composed',
        reason: '同时解决顶区偏平与领口支撑不足两个观察点：自然三七侧分拉高比例，枪灰细钛框与藏青针织 Polo 叠出克制的成熟氛围。',
        keywords: ['轻熟', '利落', '通勤'],
        addresses: ['obs_1', 'obs_2'],
        components: {
          hairstyle: 'textured_side_swept',
          eyewear: 'thin_titanium',
          outfit: 'navy_knit_polo',
        },
        component_details: {
          hairstyle: {
            name: '纹理三七侧分',
            tip: '按自然分线斜分露出一侧额角，顶区吹出柔和弧度，沉稳不显老气。',
            palette: [],
          },
          eyewear: {
            name: '枪灰细边钛金属框',
            tip: '轻量极细镜框降低视觉负担，柔和收拢中庭并增强理性斯文质感。',
            palette: [],
          },
          outfit: {
            name: '深藏青针织 Polo',
            tip: '细针织开领勾勒颈部与肩颈线条，深藏青显稳重且不闷热。',
            palette: [
              { name: '深海藏青', hex: '#223044' },
              { name: '暖岩灰', hex: '#8E887E' },
              { name: '象牙白', hex: '#F3EFE6' },
            ],
          },
        },
        feasibility: {
          status: 'ready_now',
          note: '当前发长与发量预计可直接修剪成型，日常只需吹风机定出分线。',
        },
        barber_card: {
          title: '纹理三七侧分',
          top: '保留偏长顶区层次，方便自然向一侧梳理出柔和弧度，避免紧贴头皮。',
          sides: '耳周与鬓角利落收窄，上部留衔接过渡区防止出现断层。',
          fringe: '做自然三七斜分并轻露一侧额头，较长侧刘海控制在眉上微弧位置。',
          back: '后部顺着头骨弧度做渐进修薄，保持侧面轮廓饱满利落。',
          styling: '吹风机顺分线方向抬起发根吹干，用少量轻定型喷雾或发泥定出纹理。',
          confirm: ['按自然发旋方向确定左分或右分，不硬拗反方向', '确认日常可接受 3 分钟吹整'],
        },
        action_steps: [
          { order: 1, action: '按沟通卡剪出自然三七侧分，先练会吹风机抬发根分线', budget_band: 'low' },
          { order: 2, action: '入手一件合肩深藏青细针织 Polo 或挺括衬衫作为核心上衣', budget_band: 'medium' },
          { order: 3, action: '如需装饰或配镜，到店试戴窄边哑光枪灰钛框确认鼻梁贴合度', budget_band: 'medium' },
        ],
        image_status: 'ready',
        quality_status: 'passed',
        image_url: './assets/style_minimal.jpg',
        image_note: null,
        attempts: 1,
      },
      {
        plan_id: 'breakthrough',
        name: '松弛层次探索',
        design_intent: '低饱和复古叠穿 · 更有记忆点的个性跨度',
        visual_intent: 'relaxed, distinctive and editorial',
        reason: '在保留真实五官的前提下，拉长前额分界层次并换上透明灰板材框与橄榄绿挺括衬衫外套，呈现出完全不同于平时的松弛文艺质感。',
        keywords: ['松弛', '层次感', '个性反差'],
        addresses: ['obs_1', 'obs_2'],
        components: {
          hairstyle: 'soft_curtain_part',
          eyewear: 'translucent_gray_acetate',
          outfit: 'olive_overshirt',
        },
        component_details: {
          hairstyle: {
            name: '柔和自然八字中分',
            tip: '前额保留柔和中分弧度修饰额角，发尾保持自然空气感不厚重。',
            palette: [],
          },
          eyewear: {
            name: '透明灰板材镜框',
            tip: '半透明灰板材自带柔和设计感，比全黑粗框轻盈且更衬肤色。',
            palette: [],
          },
          outfit: {
            name: '橄榄绿挺括衬衫外套',
            tip: '内搭干净浅色圆领 T 恤，利用低饱和橄榄绿与挺括肩线拉出纵向层次。',
            palette: [
              { name: '苔藓橄榄', hex: '#6F7B58' },
              { name: '燕麦米白', hex: '#EFECE5' },
              { name: '深炭灰', hex: '#343638' },
            ],
          },
        },
        feasibility: {
          status: 'needs_confirmation',
          note: '中分对前额发长和发质顺服度有一定要求，如前发偏短可先蓄发 3～5 周或与理发师确认处理方式。',
        },
        barber_card: {
          title: '柔和自然八字中分',
          top: '保留足够顶部与前额长度，内部做柔和去量而非打薄过度，保留空气感。',
          sides: '两侧做自然压贴修剪，保留适度厚度与顶区连贯，不做高推白。',
          fringe: '前额做松弛中分或微偏分弧度，修饰两侧额角并自然露出眉心。',
          back: '后颈保留自然收尾，避免剪得过短破坏整体松弛比例。',
          styling: '洗后从额中向两侧轻吹发根定出 C 形弧度，用轻质造型乳维持线条不毛躁。',
          confirm: ['到店确认前额现有长度是否够做自然八字中分', '如发质偏硬，询问是否需要轻软化或纹理烫辅助'],
        },
        action_steps: [
          { order: 1, action: '先用一件橄榄绿挺括衬衫外套内搭白 T，快速体验风格反差', budget_band: 'medium' },
          { order: 2, action: '到眼镜店试戴半透明灰板材镜框，注意镜腿宽度不夹太阳穴', budget_band: 'medium' },
          { order: 3, action: '按发长节奏蓄发并携沟通卡请理发师修出中分层次', budget_band: 'medium' },
        ],
        image_status: 'ready',
        quality_status: 'passed',
        image_url: './assets/style_city.jpg',
        image_note: null,
        attempts: 1,
      },
    ],
  };

  const state = {
    apiBase: window.location.protocol === 'file:' ? DEFAULT_LOCAL_API : '',
    apiProbed: window.location.protocol === 'file:',
    file: null,
    previewUrl: '',
    jobId: null,
    accessToken: null,
    result: null,
    selectedPlanIndex: 0,
    hasInitializedSelection: false,
    viewedReportId: null,
    feedbackReportId: null,
    feedbackSubmissionId: null,
    feedbackSubmitted: false,
    feedbackDraft: {
      identity: '',
      favorite_plan_id: '',
      try_plan_id: '',
      surprise: '',
      issues: [],
      comment: '',
    },
    blobCache: new Map(), // `${jobId}:${assetPath}` -> blobUrl
    assetInflight: new Map(),
    timer: null,
    controller: null,
    run: 0,
  };

  const $ = selector => document.querySelector(selector);
  const screens = () => [...document.querySelectorAll('.screen')];

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function generateUuid() {
    if (window.crypto && typeof window.crypto.randomUUID === 'function') {
      return window.crypto.randomUUID();
    }
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, ch => {
      const rand = Math.floor(Math.random() * 16);
      const val = ch === 'x' ? rand : (rand & 0x3) | 0x8;
      return val.toString(16);
    });
  }

  function formatConfirmField(confirmVal) {
    if (Array.isArray(confirmVal)) {
      const items = confirmVal.map(s => String(s || '').trim()).filter(Boolean);
      return items.length ? items.map(s => `• ${s}`).join('\n') : '结合现场发质与理发师沟通确认。';
    }
    const text = String(confirmVal || '').trim();
    return text || '结合现场发质与理发师沟通确认。';
  }

  function getPlanFeasibilityStatus(plan) {
    if (!plan || !plan.feasibility) return 'needs_confirmation';
    if (typeof plan.feasibility === 'string') return plan.feasibility;
    return plan.feasibility.status || 'needs_confirmation';
  }

  function getPlanFeasibilityNote(plan) {
    if (!plan) return '';
    if (plan.feasibility && typeof plan.feasibility === 'object') {
      return plan.feasibility.note || '';
    }
    return plan.feasibility_note || '';
  }

  function revokeAllBlobUrls() {
    for (const url of state.blobCache.values()) {
      try {
        URL.revokeObjectURL(url);
      } catch {
        // ignore
      }
    }
    state.blobCache.clear();
    state.assetInflight.clear();
  }

  function formatDateTime(tsSeconds) {
    if (!tsSeconds) return '';
    const d = new Date(Number(tsSeconds) * 1000);
    if (Number.isNaN(d.getTime())) return '';
    return d.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  function authHeaders(token = state.accessToken) {
    return token ? { Authorization: `Bearer ${token}` } : {};
  }

  async function ensureApiBase() {
    if (typeof window.STYLE_AI_API_BASE === 'string') {
      state.apiBase = window.STYLE_AI_API_BASE.replace(/\/+$/, '');
      state.apiProbed = true;
      return state.apiBase;
    }
    if (state.apiProbed) return state.apiBase;
    try {
      const probe = new AbortController();
      const timeoutId = setTimeout(() => probe.abort(), 1800);
      const res = await fetch('/api/health', { signal: probe.signal });
      clearTimeout(timeoutId);
      const contentType = res.headers.get('content-type') || '';
      if (res.ok && contentType.includes('application/json')) {
        const body = await res.json();
        if (body && body.ok) {
          state.apiBase = '';
          state.apiProbed = true;
          return state.apiBase;
        }
      }
    } catch {
      // Fallback to local backend port when opened from static dev server
    }
    state.apiBase = DEFAULT_LOCAL_API;
    state.apiProbed = true;
    return state.apiBase;
  }

  async function safeJson(response) {
    const text = await response.text();
    if (!text) return {};
    try {
      return JSON.parse(text);
    } catch {
      throw new Error(`服务端响应格式异常（HTTP ${response.status}）`);
    }
  }

  function clearErrors() {
    ['#form-error', '#export-error', '#delete-error', '#fb-error', '#history-error'].forEach(sel => {
      const el = $(sel);
      if (el) el.textContent = '';
    });
  }

  function show(screenName) {
    screens().forEach(el => el.classList.toggle('is-active', el.dataset.screen === screenName));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // ==================== PRIVATE ASSET LOADER ====================
  function assetCacheKey(jobId, assetPath) {
    return `${jobId}:${assetPath}`;
  }

  function getCachedAssetUrl(resultObj, assetPath) {
    if (!assetPath) return '';
    if (resultObj?.is_demo) return assetPath;
    return state.blobCache.get(assetCacheKey(resultObj?.id || '', assetPath)) || '';
  }

  async function fetchPrivateImage(resultObj, assetPath, token = state.accessToken) {
    if (!assetPath) return '';
    if (resultObj?.is_demo) return assetPath;
    if (!token || !resultObj?.id) return '';

    const key = assetCacheKey(resultObj.id, assetPath);
    if (state.blobCache.has(key)) return state.blobCache.get(key);
    if (state.assetInflight.has(key)) return state.assetInflight.get(key);

    const promise = (async () => {
      try {
        const base = await ensureApiBase();
        const url = assetPath.startsWith('http://') || assetPath.startsWith('https://')
          ? assetPath
          : `${base}${assetPath}`;
        const res = await fetch(url, {
          headers: authHeaders(token),
          cache: 'no-store',
        });
        if (!res.ok) return '';
        const blob = await res.blob();
        const blobUrl = URL.createObjectURL(blob);
        if (state.result?.id !== resultObj.id) {
          URL.revokeObjectURL(blobUrl);
          return '';
        }
        state.blobCache.set(key, blobUrl);
        return blobUrl;
      } catch {
        return '';
      } finally {
        state.assetInflight.delete(key);
      }
    })();

    state.assetInflight.set(key, promise);
    return promise;
  }

  function prefetchReadyAssets(resultObj) {
    if (!resultObj || resultObj.is_demo || !state.accessToken) return;
    const targets = [];
    if (resultObj.original_image_url) {
      targets.push({ path: resultObj.original_image_url });
    }
    (resultObj.plans || []).forEach(plan => {
      if (plan.image_status === 'ready' && plan.image_url) {
        targets.push({ path: plan.image_url });
      }
    });

    targets.forEach(item => {
      const key = assetCacheKey(resultObj.id, item.path);
      if (state.blobCache.has(key) || state.assetInflight.has(key)) return;
      fetchPrivateImage(resultObj, item.path, state.accessToken).then(blobUrl => {
        if (!blobUrl || state.result?.id !== resultObj.id) return;
        renderPlansGrid();
        renderExportBar();
      });
    });
  }

  // ==================== EVENTS TELEMETRY ====================
  function sendEvent(eventName, planId = null) {
    const resObj = state.result;
    if (!resObj || resObj.is_demo || !state.accessToken || !JOB_ID_RE.test(resObj.id || '')) {
      return;
    }
    const payload = {
      event_id: generateUuid(),
      event: eventName,
      plan_id: planId,
    };
    const jobId = resObj.id;
    const token = state.accessToken;
    ensureApiBase()
      .then(base =>
        fetch(`${base}/api/jobs/${encodeURIComponent(jobId)}/events`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...authHeaders(token),
          },
          body: JSON.stringify(payload),
        })
      )
      .catch(() => {});
  }

  // ==================== HISTORY V4 (LIGHTWEIGHT INDEX ONLY) ====================
  function loadHistory() {
    try {
      const parsed = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      if (!Array.isArray(parsed)) return [];
      return parsed.filter(item => item && typeof item.id === 'string' && JOB_ID_RE.test(item.id));
    } catch {
      return [];
    }
  }

  function saveHistoryIndex(resultObj, token) {
    if (!resultObj || resultObj.is_demo || !token || !JOB_ID_RE.test(resultObj.id || '')) return;
    const list = loadHistory().filter(item => item.id !== resultObj.id);
    list.unshift({
      id: resultObj.id,
      pipeline_version: 'v2',
      access_token: token,
      created_at: resultObj.created_at || Math.floor(Date.now() / 1000),
      expires_at: resultObj.expires_at || null,
    });
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 10)));
    refreshHistoryBadge();
  }

  function removeHistoryEntry(jobId) {
    const remaining = loadHistory().filter(item => item.id !== jobId);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(remaining));
    refreshHistoryBadge();
  }

  function refreshHistoryBadge() {
    const count = loadHistory().length;
    const badge = $('#history-count');
    if (!badge) return;
    if (count > 0) {
      badge.textContent = String(count);
      badge.hidden = false;
    } else {
      badge.hidden = true;
    }
  }

  // ==================== NAVIGATION & UPLOAD STUDIO ====================
  const input = $('#photo-input');
  const dropzone = $('#dropzone');
  const studioConfig = $('#studio-config');
  const preview = $('#photo-preview');
  const primaryCta = $('#primary-cta');
  const primaryCtaText = $('#primary-cta-text');
  const formError = $('#form-error');
  const consentCheckbox = $('#consent-checkbox');

  function syncUploadStudioUI() {
    const hasPhoto = Boolean(state.file);
    dropzone.hidden = hasPhoto;
    studioConfig.hidden = !hasPhoto;
    primaryCtaText.textContent = hasPhoto ? '开始个人形象改造分析' : '选择照片开始形象改造';
  }

  function setFile(file) {
    if (!file) return;
    clearErrors();
    if (!file.type || !file.type.startsWith('image/')) {
      formError.textContent = '请选择有效的图片文件（JPG / PNG / WebP）。';
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      formError.textContent = '图片大小不能超过 10MB，请压缩后重试。';
      return;
    }
    state.file = file;
    if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = URL.createObjectURL(file);
    preview.src = state.previewUrl;
    $('#loading-photo').src = state.previewUrl;
    $('#unusable-photo').src = state.previewUrl;
    $('#photo-filename').textContent = file.name || '已选择人像照片';
    input.value = '';
    syncUploadStudioUI();
  }

  function clearPhoto() {
    state.file = null;
    if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = '';
    input.value = '';
    preview.removeAttribute('src');
    $('#loading-photo').removeAttribute('src');
    $('#unusable-photo').removeAttribute('src');
    clearErrors();
    syncUploadStudioUI();
  }

  input.addEventListener('change', () => setFile(input.files[0]));
  dropzone.addEventListener('dragover', event => {
    event.preventDefault();
    dropzone.classList.add('dragging');
  });
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragging'));
  dropzone.addEventListener('drop', event => {
    event.preventDefault();
    dropzone.classList.remove('dragging');
    setFile(event.dataTransfer.files[0]);
  });

  $('#reselect-photo').addEventListener('click', () => input.click());
  $('#remove-photo').addEventListener('click', clearPhoto);

  document.querySelectorAll('.goal-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.goal-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });

  document.querySelectorAll('.cohort-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.cohort-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });

  consentCheckbox.addEventListener('change', () => {
    if (consentCheckbox.checked && formError.textContent.includes('同意')) {
      formError.textContent = '';
    }
  });

  primaryCta.addEventListener('click', () => {
    if (!state.file) {
      input.click();
      return;
    }
    if (!consentCheckbox.checked) {
      formError.textContent = '请先勾选同意照片分析与隐私处理说明后再开始分析。';
      return;
    }
    startAnalysis();
  });

  document.querySelectorAll('[data-nav="home"]').forEach(el => {
    el.addEventListener('click', event => {
      event.preventDefault();
      clearErrors();
      show('home');
    });
  });

  $('#nav-guide')?.addEventListener('click', event => {
    event.preventDefault();
    show('home');
    setTimeout(() => {
      $('#system-guide')?.scrollIntoView({ behavior: 'smooth' });
    }, 60);
  });

  $('#nav-start-btn')?.addEventListener('click', () => {
    show('home');
    $('#upload-studio')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (!state.file) {
      setTimeout(() => input.click(), 220);
    }
  });

  $('#unusable-reupload-btn')?.addEventListener('click', () => {
    resetToHomeUpload();
    setTimeout(() => input.click(), 120);
  });

  $('#unusable-home-btn')?.addEventListener('click', resetToHomeUpload);

  function openDemoReport() {
    state.run += 1;
    clearTimeout(state.timer);
    state.controller?.abort();
    state.controller = null;
    state.jobId = null;
    state.accessToken = null;
    revokeAllBlobUrls();
    clearErrors();
    primaryCta.disabled = false;

    state.result = DEMO_RESULT;
    state.hasInitializedSelection = true;
    const recIdx = DEMO_RESULT.plans.findIndex(p => p.plan_id === DEMO_RESULT.recommended_plan_id);
    state.selectedPlanIndex = recIdx >= 0 ? recIdx : 0;
    renderFullResults();
    show('results');
  }

  $('#demo-report-btn')?.addEventListener('click', openDemoReport);
  $('#hero-demo-link')?.addEventListener('click', openDemoReport);

  // ==================== JOB LIFECYCLE & PROGRESSIVE POLLING ====================
  function updateLoadingScreenProgress(payload) {
    const stage = payload.stage || 'analyzing';
    const stageIndex = {
      queued: 0,
      analyzing: 1,
      generating_images: 2,
      ready: 3,
      photo_unusable: 0,
      error: 0,
    }[stage] ?? 1;
    const pct = Math.max(8, Math.min(100, Number(payload.progress || 0) || [8, 22, 55, 100][stageIndex]));
    const bar = $('#progress');
    if (bar) bar.style.width = `${pct}%`;

    const copy = {
      queued: ['已接收人像照片', '正在校验图片清晰度、方向与格式'],
      analyzing: ['正在诊断当前造型并规划 3 套方案', '分析发型结构、可见发长、镜框与近脸上衣，制定差异化改造方案'],
      generating_images: ['三套规划已就绪，正在合成效果图', '正在并行生成日常升级 / 气质进阶 / 潜力突破效果图'],
      ready: ['改造报告已就绪', '正在为你展开对比图与理发师沟通卡'],
      error: ['分析中断', payload.error || '请检查配置后重试'],
    }[stage] || ['正在分析你的照片', '请稍候'];

    $('#loading-title').textContent = copy[0];
    $('#loading-subtitle').textContent = copy[1];

    document.querySelectorAll('.step-indicators span').forEach((step, idx) => {
      step.classList.toggle('done', idx < stageIndex);
      step.classList.toggle('active', idx === stageIndex);
    });
  }

  function renderUnusableGuidance(payload) {
    const diag = payload.diagnosis || {};
    $('#unusable-summary').textContent = diag.summary || '未能从该照片中稳定识别单人正面发型与面部基础。';
    const reasons = Array.isArray(diag.limitations) && diag.limitations.length
      ? diag.limitations
      : [payload.error || '请更换一张光线均匀、五官清晰的单人正面或半身照重试。'];
    $('#unusable-reasons').innerHTML = reasons.map(r => `<li>${escapeHtml(r)}</li>`).join('');
    if (state.previewUrl) {
      $('#unusable-photo').src = state.previewUrl;
    }
    show('unusable');
  }

  function fail(reason, run = state.run) {
    if (run !== state.run || reason?.name === 'AbortError') return;
    clearTimeout(state.timer);
    state.controller = null;
    state.jobId = null;
    primaryCta.disabled = false;
    if (state.result && Array.isArray(state.result.plans) && state.result.plans.length > 0 && !state.result.is_demo) {
      state.result.status = 'failed';
      state.result.error = reason?.message || state.result.error || '效果图生成异常，请保留下方诊断与 Tony 卡。';
      renderProgressiveBanner();
      renderExportBar();
      return;
    }
    show('home');
    formError.textContent = reason?.message || '分析失败，请检查后端服务状态后重试。';
    $('#upload-studio')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  async function poll(jobId, token, run, controller, startedAt, transientErrors = 0) {
    if (run !== state.run) return;
    if (Date.now() - startedAt > MAX_POLL_DURATION_MS) {
      throw new Error('分析等待已达上限，请稍后重试。');
    }

    const base = await ensureApiBase();
    let statusResponse;
    try {
      statusResponse = await fetch(`${base}/api/jobs/${encodeURIComponent(jobId)}`, {
        headers: authHeaders(token),
        signal: controller.signal,
        cache: 'no-store',
      });
    } catch (netErr) {
      if (netErr?.name === 'AbortError') return;
      if (transientErrors < MAX_TRANSIENT_ERRORS) {
        state.timer = setTimeout(
          () => poll(jobId, token, run, controller, startedAt, transientErrors + 1).catch(err => fail(err, run)),
          1800
        );
        return;
      }
      throw new Error('无法连接后端服务（请确认 8000 端口服务已启动）。');
    }

    if (!statusResponse.ok) {
      if (statusResponse.status >= 500 && transientErrors < MAX_TRANSIENT_ERRORS) {
        state.timer = setTimeout(
          () => poll(jobId, token, run, controller, startedAt, transientErrors + 1).catch(err => fail(err, run)),
          1800
        );
        return;
      }
      const errBody = await safeJson(statusResponse).catch(() => ({}));
      throw new Error(errBody.detail || `获取任务状态失败（HTTP ${statusResponse.status}）`);
    }

    const payload = await safeJson(statusResponse);
    if (run !== state.run) return;

    updateLoadingScreenProgress(payload);

    if (payload.stage === 'photo_unusable') {
      state.jobId = null;
      state.result = payload;
      primaryCta.disabled = false;
      renderUnusableGuidance(payload);
      return;
    }

    if (payload.status === 'cancelled') {
      state.jobId = null;
      primaryCta.disabled = false;
      if (state.result && state.result.plans?.length > 0 && !state.result.is_demo) {
        state.result = payload;
        renderProgressiveBanner();
        renderPlansGrid();
        renderExportBar();
        return;
      }
      show('home');
      return;
    }

    const hasPlans = Boolean(payload.diagnosis && Array.isArray(payload.plans) && payload.plans.length > 0);
    if (hasPlans) {
      const isFirstArrival = !state.hasInitializedSelection || state.result?.id !== payload.id;
      state.result = payload;
      if (isFirstArrival) {
        const recIdx = payload.plans.findIndex(p => p.plan_id === payload.recommended_plan_id);
        state.selectedPlanIndex = recIdx >= 0 ? recIdx : 0;
        state.hasInitializedSelection = true;
        renderFullResults();
        show('results');
        if (state.viewedReportId !== payload.id) {
          state.viewedReportId = payload.id;
          sendEvent('report_viewed', null);
        }
      } else {
        renderProgressiveBanner();
        renderPlansGrid();
        renderExportBar();
        syncFeedbackSection();
      }
      prefetchReadyAssets(payload);
    }

    if (payload.status === 'completed' || payload.status === 'partial') {
      state.jobId = null;
      primaryCta.disabled = false;
      saveHistoryIndex(payload, token);
      renderProgressiveBanner();
      renderPlansGrid();
      renderExportBar();
      syncFeedbackSection();
      prefetchReadyAssets(payload);
      return;
    }

    if (payload.status === 'failed') {
      state.jobId = null;
      primaryCta.disabled = false;
      if (hasPlans) {
        renderProgressiveBanner();
        renderPlansGrid();
        renderExportBar();
        syncFeedbackSection();
        return;
      }
      throw new Error(payload.error || '分析失败，请稍后重试。');
    }

    state.timer = setTimeout(
      () => poll(jobId, token, run, controller, startedAt, 0).catch(err => fail(err, run)),
      1200
    );
  }

  async function startAnalysis() {
    if (!state.file || primaryCta.disabled) return;
    clearErrors();
    primaryCta.disabled = true;
    state.run += 1;
    const run = state.run;
    clearTimeout(state.timer);
    state.controller?.abort();
    const controller = new AbortController();
    state.controller = controller;

    revokeAllBlobUrls();
    state.result = null;
    state.hasInitializedSelection = false;
    state.viewedReportId = null;
    state.feedbackReportId = null;
    state.feedbackSubmissionId = null;
    state.feedbackSubmitted = false;

    updateLoadingScreenProgress({ stage: 'queued', progress: 8 });
    show('loading');

    const goalVal = document.querySelector('.goal-pill.active')?.dataset.goal || 'clean';
    const cohortVal = document.querySelector('.cohort-pill.active')?.dataset.cohort || 'unknown';

    const data = new FormData();
    data.append('photo', state.file);
    data.append('pipeline_version', 'v2');
    data.append('goal', goalVal);
    data.append('cohort', cohortVal);
    data.append('consent', 'true');

    try {
      const base = await ensureApiBase();
      const response = await fetch(`${base}/api/jobs`, {
        method: 'POST',
        body: data,
        signal: controller.signal,
      });
      const payload = await safeJson(response);
      if (!response.ok) {
        throw new Error(payload.detail || `创建任务失败（HTTP ${response.status}）`);
      }
      if (!payload.job_id || !payload.access_token) {
        throw new Error('服务端未返回有效的任务 ID 或访问凭据');
      }
      state.jobId = payload.job_id;
      state.accessToken = payload.access_token;
      await poll(payload.job_id, payload.access_token, run, controller, Date.now(), 0);
    } catch (reason) {
      fail(reason, run);
    }
  }

  function cancelAnalysis(returnHome = true) {
    const activeJobId = state.jobId;
    const activeToken = state.accessToken;
    state.run += 1;
    state.jobId = null;
    clearTimeout(state.timer);
    state.controller?.abort();
    state.controller = null;
    primaryCta.disabled = false;

    if (activeJobId && JOB_ID_RE.test(activeJobId) && activeToken) {
      ensureApiBase().then(base => {
        fetch(`${base}/api/jobs/${encodeURIComponent(activeJobId)}/cancel`, {
          method: 'POST',
          headers: authHeaders(activeToken),
        }).catch(() => {});
      });
    }
    if (returnHome) {
      show('home');
    } else if (state.result) {
      state.result.status = 'cancelled';
      state.result.stage = 'cancelled';
      (state.result.plans || []).forEach(p => {
        if (!['ready', 'failed', 'skipped', 'cancelled'].includes(p.image_status)) {
          p.image_status = 'cancelled';
        }
      });
      renderProgressiveBanner();
      renderPlansGrid();
      renderExportBar();
    }
  }

  $('#cancel-btn').addEventListener('click', () => cancelAnalysis(true));
  $('#progressive-cancel-btn').addEventListener('click', () => cancelAnalysis(false));

  // ==================== RESULTS RENDERING ====================
  function renderProgressiveBanner() {
    const resObj = state.result;
    const mockBanner = $('#mock-banner');
    const progBanner = $('#progressive-banner');
    if (!resObj) return;

    mockBanner.hidden = !resObj.is_mock;

    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];
    const readyCount = plans.filter(p => p.image_status === 'ready').length;
    const cancelBtn = $('#progressive-cancel-btn');

    progBanner.classList.remove('is-partial', 'is-failed');

    if (resObj.status === 'processing') {
      progBanner.hidden = false;
      $('#progressive-title').textContent = `三套规划已就绪，正在后台生成效果图（已就绪 ${readyCount} / ${plans.length}）`;
      $('#progressive-sub').textContent = '你可以先浏览当前诊断、组件拆解与理发师沟通卡，效果图完成后会自动展示。';
      $('#progressive-pct').textContent = `${Math.round(Number(resObj.progress || 40))}%`;
      cancelBtn.hidden = false;
    } else if (resObj.status === 'partial') {
      progBanner.hidden = false;
      progBanner.classList.add('is-partial');
      $('#progressive-title').textContent = `已完成部分效果图（${readyCount} / ${plans.length} 套可用）`;
      $('#progressive-sub').textContent = '未生成图片的方案依然保留完整的诊断理由、单品拆解与理发师沟通卡。';
      $('#progressive-pct').textContent = `${readyCount}/${plans.length}`;
      cancelBtn.hidden = true;
    } else if (resObj.status === 'failed') {
      progBanner.hidden = false;
      progBanner.classList.add('is-failed');
      $('#progressive-title').textContent = '效果图未能生成成功';
      $('#progressive-sub').textContent = resObj.error || '你仍可查看本次诊断结论与理发师沟通卡，或更换照片重试。';
      $('#progressive-pct').textContent = '0/3';
      cancelBtn.hidden = true;
    } else if (resObj.status === 'cancelled') {
      progBanner.hidden = false;
      progBanner.classList.add('is-partial');
      $('#progressive-title').textContent = '已停止剩余效果图生成';
      $('#progressive-sub').textContent = '已生成的方案与全部理发师沟通卡仍保留在当前页面。';
      $('#progressive-pct').textContent = `${readyCount}/${plans.length}`;
      cancelBtn.hidden = true;
    } else {
      progBanner.hidden = true;
      cancelBtn.hidden = true;
    }
  }

  function renderDiagnosis() {
    const resObj = state.result;
    if (!resObj) return;
    const diag = resObj.diagnosis || {};
    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];
    const recPlan = plans.find(p => p.plan_id === resObj.recommended_plan_id) || plans[0];

    $('#results-eyebrow').textContent = resObj.is_demo
      ? 'DEMO PREVIEW · 示例男士改造报告（上传你的正面照可生成真实报告）'
      : `YOUR MAKEOVER BLUEPRINT · 改造目标：${GOAL_ZH[resObj.goal] || resObj.goal || '个人形象升级'}`;

    if (recPlan) {
      const tier = PLAN_TIER_META[recPlan.plan_id]?.zh || '主推方案';
      $('#primary-style-pill').textContent = `主推方案 · ${tier} · ${recPlan.name}`;
    } else {
      $('#primary-style-pill').textContent = '个人形象诊断';
    }
    $('#primary-vibes').textContent = resObj.recommendation_reason || '';
    $('#diagnosis-summary').textContent = diag.summary || '';

    const obsList = Array.isArray(diag.observations) ? diag.observations : [];
    $('#diagnosis-observations').innerHTML = obsList
      .map(
        (obs, idx) => `
          <div class="obs-card">
            <span class="obs-tag">${escapeHtml(OBS_ID_ZH[obs.id] || `观察 0${idx + 1}`)}</span>
            <p class="obs-fact">${escapeHtml(obs.observation || '')}</p>
            <p class="obs-opp"><strong>潜力方向：</strong>${escapeHtml(obs.opportunity || '')}</p>
          </div>`
      )
      .join('');

    const strengths = Array.isArray(diag.strengths) ? diag.strengths : [];
    $('#diagnosis-strengths').innerHTML = strengths
      .map(str => `<span>✓ ${escapeHtml(str)}</span>`)
      .join('');

    const limitations = Array.isArray(diag.limitations) ? diag.limitations.filter(Boolean) : [];
    const limBox = $('#diagnosis-limitations');
    if (limitations.length) {
      limBox.hidden = false;
      limBox.textContent = `观察说明：${limitations.join('；')}`;
    } else {
      limBox.hidden = true;
      limBox.textContent = '';
    }

    $('#delete-result').hidden = Boolean(resObj.is_demo);
  }

  function renderPlansGrid() {
    const resObj = state.result;
    if (!resObj) return;
    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];

    $('#plans-grid').innerHTML = plans
      .map((plan, idx) => {
        const isSelected = idx === state.selectedPlanIndex;
        const isRecommended = plan.plan_id === resObj.recommended_plan_id;
        const tier = PLAN_TIER_META[plan.plan_id] || { index: `0${idx + 1}`, zh: plan.plan_id, en: 'PLAN' };
        const feasStatus = getPlanFeasibilityStatus(plan);
        const feas = FEASIBILITY_META[feasStatus] || FEASIBILITY_META.needs_confirmation;
        const imgStatus = plan.image_status || 'pending';
        const resolvedUrl = imgStatus === 'ready' ? getCachedAssetUrl(resObj, plan.image_url) : '';
        const details = plan.component_details || {};

        let visualInner = '';
        if (imgStatus === 'ready' && resolvedUrl) {
          const qcTag = plan.quality_status === 'unavailable'
            ? '<span class="qc-subtle-tag">质感自检暂不可用</span>'
            : '';
          visualInner = `
            <div class="card-top-badges">
              ${isRecommended ? '<span class="rec-badge">★ 依据目标主推</span>' : '<span></span>'}
              ${qcTag}
            </div>
            <img src="${escapeHtml(resolvedUrl)}" alt="${escapeHtml(plan.name || tier.zh)}">
            <button class="img-download-pill" type="button" data-download-plan="${escapeHtml(plan.plan_id)}">保存此图</button>
          `;
        } else {
          const isLoading = ['pending', 'generating', 'checking', 'retrying'].includes(imgStatus) ||
            (imgStatus === 'ready' && !resolvedUrl);
          const statusCopy = imgStatus === 'ready'
            ? ['正在加载私有图片…', '已完成生成，正在通过安全通道加载预览']
            : IMAGE_STATUS_COPY[imgStatus] || ['准备中', '请稍候'];
          const detailNote = imgStatus === 'failed' && plan.image_note ? plan.image_note : statusCopy[1];
          visualInner = `
            <div class="card-top-badges">
              ${isRecommended ? '<span class="rec-badge">★ 依据目标主推</span>' : '<span></span>'}
            </div>
            <div class="image-state-placeholder ${isLoading ? 'is-loading' : ''}">
              ${isLoading ? '<span class="image-state-spinner" aria-hidden="true"></span>' : ''}
              <strong>${escapeHtml(statusCopy[0])}</strong>
              <small>${escapeHtml(detailNote)}</small>
            </div>
          `;
        }

        const compChips = ['hairstyle', 'eyewear', 'outfit']
          .map(k => details[k]?.name)
          .filter(Boolean)
          .map(name => `<span>${escapeHtml(name)}</span>`)
          .join('');

        return `
          <article class="style-card ${isSelected ? 'is-selected' : ''} ${isRecommended ? 'is-recommended' : ''}" data-plan-idx="${idx}" tabindex="0" role="button">
            <div class="card-visual v2-card-visual tone-${idx % 4}">${visualInner}</div>
            <div class="card-body">
              <div class="card-index-row">
                <span>${tier.index} · ${tier.zh}</span>
                <span class="feasibility-pill ${feas.cls}">${escapeHtml(feas.label)}</span>
              </div>
              <h3>${escapeHtml(plan.name || tier.zh)}</h3>
              <p class="card-headline">${escapeHtml(plan.design_intent || '')}</p>
              <p class="card-reason">${escapeHtml(plan.reason || '')}</p>
              <div class="mini-comps">${compChips}</div>
              <div class="card-footer-row">
                <span>${isSelected ? '当前查看下方详单与 Tony 卡' : '点击查看详单与 Tony 卡'}</span>
                <span class="arrow-circle">→</span>
              </div>
            </div>
          </article>`;
      })
      .join('');

    document.querySelectorAll('.style-card').forEach(card => {
      const activate = () => {
        const nextIdx = Number(card.dataset.planIdx || 0);
        if (nextIdx !== state.selectedPlanIndex) {
          state.selectedPlanIndex = nextIdx;
          const selected = plans[nextIdx];
          if (selected?.plan_id) {
            sendEvent('plan_viewed', selected.plan_id);
          }
          renderPlansGrid();
          renderActivePlanDetails();
          renderExportBar();
        }
      };
      card.addEventListener('click', event => {
        if (event.target.closest('[data-download-plan]')) return;
        activate();
      });
      card.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          activate();
        }
      });
    });

    document.querySelectorAll('[data-download-plan]').forEach(btn => {
      btn.addEventListener('click', event => {
        event.stopPropagation();
        const planId = btn.dataset.downloadPlan;
        const plan = plans.find(p => p.plan_id === planId);
        if (plan) downloadSinglePlanImage(plan);
      });
    });
  }

  function getComponentIconSvg(category, compId) {
    if (category === 'hairstyle') {
      return `<svg viewBox="0 0 64 52" width="54" height="44" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M16 32c0-13 7-21 16-21s16 8 16 21"/><path d="M18 24c5-2 10-6 14-11 4 5 9 9 14 11"/><path d="M22 33c0 7 4.5 12 10 12s10-5 10-12"/></svg>`;
    }
    if (category === 'eyewear') {
      if (compId === 'none') {
        return `<svg viewBox="0 0 64 40" width="56" height="36" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 20c5-5 13-5 18 0M34 20c5-5 13-5 18 0"/><circle cx="21" cy="22" r="2" fill="currentColor"/><circle cx="43" cy="22" r="2" fill="currentColor"/></svg>`;
      }
      if (String(compId || '').includes('round')) {
        return `<svg viewBox="0 0 64 40" width="58" height="36" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="20" cy="21" r="9"/><circle cx="44" cy="21" r="9"/><path d="M29 20h6M6 19l5 1M53 20l5-1"/></svg>`;
      }
      return `<svg viewBox="0 0 64 40" width="58" height="36" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="10" y="13" width="18" height="14" rx="3"/><rect x="36" y="13" width="18" height="14" rx="3"/><path d="M28 19h8M5 17l5 1M54 18l5-1"/></svg>`;
    }
    return `<svg viewBox="0 0 64 52" width="54" height="44" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M23 11l9 8 9-8 11 7-4 14-6-3v15H22V29l-6 3-4-14 11-7Z"/><path d="M32 19v25"/></svg>`;
  }

  function renderActivePlanDetails() {
    const resObj = state.result;
    const plans = Array.isArray(resObj?.plans) ? resObj.plans : [];
    const activePlan = plans[state.selectedPlanIndex] || plans[0];
    if (!activePlan) return;

    const tier = PLAN_TIER_META[activePlan.plan_id] || { zh: '方案' };
    const details = activePlan.component_details || {};
    const feasStatus = getPlanFeasibilityStatus(activePlan);
    const feas = FEASIBILITY_META[feasStatus] || FEASIBILITY_META.needs_confirmation;

    // 1. Palette
    $('#active-palette-title').textContent = `${tier.zh} · ${activePlan.name}`;
    const palette = Array.isArray(details.outfit?.palette) && details.outfit.palette.length
      ? details.outfit.palette
      : [
          { name: '象牙白', hex: '#FAF8F3' },
          { name: '深炭灰', hex: '#2D2E30' },
          { name: '鼠尾草灰绿', hex: '#8A9680' },
        ];
    $('#dynamic-swatches').innerHTML = palette
      .map(
        sw => `
          <div class="dyn-swatch">
            <i style="background:${escapeHtml(sw.hex)}"></i>
            <b>${escapeHtml(sw.name || '')}</b>
            <small>${escapeHtml(sw.hex)}</small>
          </div>`
      )
      .join('');

    // 2. Feasibility + addressed observations
    const feasBadge = $('#active-feasibility-badge');
    feasBadge.textContent = feas.label;
    feasBadge.className = `feasibility-badge ${feas.cls}`;
    $('#active-feasibility-note').textContent = getPlanFeasibilityNote(activePlan);

    const obsMap = new Map(
      ((resObj.diagnosis && resObj.diagnosis.observations) || []).map(o => [o.id, o])
    );
    const addressedIds = Array.isArray(activePlan.addresses) ? activePlan.addresses : [];
    $('#active-addressed-list').innerHTML = addressedIds
      .map(obsId => {
        const obs = obsMap.get(obsId);
        if (!obs) return '';
        return `<div class="addressed-item"><b>回应观察</b>${escapeHtml(obs.observation)}</div>`;
      })
      .filter(Boolean)
      .join('');

    // 3. Three-component breakdown
    $('#atelier-title').textContent = `${activePlan.name} · 发型、镜框与上衣拆解`;
    const compRows = [
      { key: 'hairstyle', idx: '01', cat: '发型设计', detail: details.hairstyle, rawId: activePlan.components?.hairstyle },
      { key: 'eyewear', idx: '02', cat: '镜框方案', detail: details.eyewear, rawId: activePlan.components?.eyewear },
      { key: 'outfit', idx: '03', cat: '近脸上衣', detail: details.outfit, rawId: activePlan.components?.outfit },
    ];
    $('#atelier-grid').innerHTML = compRows
      .map(
        row => `
          <div class="atelier-item">
            <div class="atelier-icon-box">${getComponentIconSvg(row.key, row.rawId)}</div>
            <small>${row.idx} · ${row.cat}</small>
            <b>${escapeHtml(row.detail?.name || row.rawId || '待定')}</b>
            <p>${escapeHtml(row.detail?.tip || '')}</p>
          </div>`
      )
      .join('');

    // 4. Barber Card (Tony Brief)
    const barber = activePlan.barber_card || {};
    const hairTitle = barber.title || details.hairstyle?.name || activePlan.name;
    $('#barber-card-title').textContent = `${hairTitle} · 到店沟通卡`;
    $('#barber-rows').innerHTML = BARBER_FIELDS.map(f => {
      const valueText = f.key === 'confirm'
        ? formatConfirmField(barber.confirm)
        : (barber[f.key] || '结合现场发质与理发师沟通确认。');
      const safeHtml = escapeHtml(valueText).replace(/\n/g, '<br>');
      return `
        <div class="barber-cell ${f.full ? 'is-full' : ''}">
          <small>${f.label}</small>
          <p>${safeHtml}</p>
        </div>`;
    }).join('');

    // 5. Ordered Action Steps
    const steps = [...(activePlan.action_steps || [])].sort((a, b) => Number(a.order || 0) - Number(b.order || 0));
    $('#action-steps-list').innerHTML = steps
      .map(
        (step, idx) => `
          <li class="action-step-item">
            <span class="step-num">${step.order || idx + 1}</span>
            <div class="step-content">
              <p>${escapeHtml(step.action || '')}</p>
              <span class="budget-pill">${escapeHtml(BUDGET_ZH[step.budget_band] || '建议尝试')}</span>
            </div>
          </li>`
      )
      .join('');
  }

  function renderExportBar() {
    const resObj = state.result;
    if (!resObj) return;
    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];
    const activePlan = plans[state.selectedPlanIndex] || plans[0];
    const readyPlans = plans.filter(p => p.image_status === 'ready');
    const hasOriginal = Boolean(getCachedAssetUrl(resObj, resObj.original_image_url) || state.previewUrl);
    const activeImgReady = Boolean(activePlan && activePlan.image_status === 'ready' && getCachedAssetUrl(resObj, activePlan.image_url));

    const compBtn = $('#export-comparison-btn');
    const decBtn = $('#export-decision-btn');
    const barberBtn = $('#export-barber-btn');

    compBtn.disabled = !(hasOriginal && activeImgReady);
    decBtn.disabled = readyPlans.length === 0;
    barberBtn.disabled = !activePlan;

    if (readyPlans.length === 0) {
      $('#export-hint').textContent = '理发师沟通卡已就绪，效果图生成完成后即可导出对比图与好友决策卡';
    } else if (!activeImgReady) {
      $('#export-hint').textContent = '当前选中方案暂无效果图；你仍可导出好友决策卡与本方案理发师沟通卡';
    } else {
      $('#export-hint').textContent = `当前选中「${activePlan.name}」，可一键导出高清对比图、好友决策卡与理发师沟通卡`;
    }
  }

  function syncFeedbackSection() {
    const resObj = state.result;
    const panel = $('#feedback-panel');
    if (!resObj || resObj.is_demo || !['completed', 'partial'].includes(resObj.status)) {
      panel.hidden = true;
      return;
    }

    panel.hidden = false;
    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];

    if (state.feedbackReportId !== resObj.id) {
      state.feedbackReportId = resObj.id;
      state.feedbackSubmissionId = generateUuid();
      state.feedbackSubmitted = false;
      state.feedbackDraft = {
        identity: '',
        favorite_plan_id: '',
        try_plan_id: '',
        surprise: '',
        issues: [],
        comment: '',
      };
      $('#fb-comment').value = '';
      $('#fb-error').textContent = '';
      $('#feedback-status-pill').hidden = true;
      $('#feedback-submit-btn').disabled = false;
      $('#feedback-submit-btn').textContent = '提交反馈';
      document.querySelectorAll('#feedback-form .fb-pill').forEach(p => p.classList.remove('active'));
    }

    const renderPlanChoiceButtons = (containerId, noneLabel, fieldName) => {
      const container = $(containerId);
      if (!container) return;
      const buttonsHtml = plans
        .map(plan => {
          const tier = PLAN_TIER_META[plan.plan_id]?.zh || plan.plan_id;
          const isReady = plan.image_status === 'ready';
          const isActive = state.feedbackDraft[fieldName] === plan.plan_id;
          const label = isReady ? `${tier} · ${plan.name}` : `${tier}（未成图）`;
          return `<button type="button" class="fb-pill ${isActive ? 'active' : ''}" data-value="${escapeHtml(plan.plan_id)}" ${isReady ? '' : 'disabled'}>${escapeHtml(label)}</button>`;
        })
        .join('');
      const noneActive = state.feedbackDraft[fieldName] === 'none';
      container.innerHTML = `${buttonsHtml}<button type="button" class="fb-pill ${noneActive ? 'active' : ''}" data-value="none">${noneLabel}</button>`;
    };

    renderPlanChoiceButtons('#fb-favorite-options', '都不太喜欢', 'favorite_plan_id');
    renderPlanChoiceButtons('#fb-try-options', '目前还不敢剪', 'try_plan_id');
  }

  function renderFullResults() {
    renderProgressiveBanner();
    renderDiagnosis();
    renderPlansGrid();
    renderActivePlanDetails();
    renderExportBar();
    syncFeedbackSection();
  }

  // ==================== FEEDBACK INTERACTION ====================
  $('#feedback-form').addEventListener('click', event => {
    const btn = event.target.closest('.fb-pill');
    if (!btn || btn.disabled || state.feedbackSubmitted) return;

    const singleGroup = btn.closest('[data-fb-group]');
    if (singleGroup) {
      const field = singleGroup.dataset.fbGroup;
      state.feedbackDraft[field] = btn.dataset.value;
      singleGroup.querySelectorAll('.fb-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      $('#fb-error').textContent = '';
      return;
    }

    const multiGroup = btn.closest('[data-fb-multi]');
    if (multiGroup) {
      const val = btn.dataset.value;
      const idx = state.feedbackDraft.issues.indexOf(val);
      if (idx >= 0) {
        state.feedbackDraft.issues.splice(idx, 1);
        btn.classList.remove('active');
      } else {
        state.feedbackDraft.issues.push(val);
        btn.classList.add('active');
      }
    }
  });

  $('#feedback-form').addEventListener('submit', async event => {
    event.preventDefault();
    const resObj = state.result;
    if (!resObj || resObj.is_demo || !state.accessToken || state.feedbackSubmitted) return;

    const fbError = $('#fb-error');
    const draft = state.feedbackDraft;
    if (!draft.identity || !draft.favorite_plan_id || !draft.try_plan_id || !draft.surprise) {
      fbError.textContent = '请先完成前 4 项必选反馈（像不像本人、最喜欢哪套、真敢剪哪套、惊喜感）。';
      return;
    }

    fbError.textContent = '';
    const submitBtn = $('#feedback-submit-btn');
    submitBtn.disabled = true;
    submitBtn.textContent = '提交中…';

    try {
      const base = await ensureApiBase();
      const response = await fetch(`${base}/api/jobs/${encodeURIComponent(resObj.id)}/feedback`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders(state.accessToken),
        },
        body: JSON.stringify({
          submission_id: state.feedbackSubmissionId || generateUuid(),
          cohort: resObj.cohort || 'unknown',
          identity: draft.identity,
          favorite_plan_id: draft.favorite_plan_id,
          try_plan_id: draft.try_plan_id,
          surprise: draft.surprise,
          issues: draft.issues,
          comment: ($('#fb-comment').value || '').trim().slice(0, 500),
          price_intent: 'not_asked',
        }),
      });
      const body = await safeJson(response);
      if (!response.ok) {
        throw new Error(body.detail || `提交反馈失败（HTTP ${response.status}）`);
      }
      state.feedbackSubmitted = true;
      $('#feedback-status-pill').hidden = false;
      submitBtn.textContent = '感谢反馈，已记录';
    } catch (err) {
      fbError.textContent = err?.message || '提交失败，请稍后重试。';
      submitBtn.disabled = false;
      submitBtn.textContent = '提交反馈';
    }
  });

  // ==================== HTML5 CANVAS EXPORTERS ====================
  async function waitForFonts() {
    if (!document.fonts || !document.fonts.ready) return;
    await Promise.race([
      document.fonts.ready.catch(() => {}),
      new Promise(resolve => setTimeout(resolve, 1500)),
    ]);
  }

  function loadImageElement(src) {
    return new Promise((resolve, reject) => {
      if (!src) {
        reject(new Error('缺少图片资源'));
        return;
      }
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error('图片加载失败'));
      img.src = src;
    });
  }

  function drawRoundedRectPath(ctx, x, y, w, h, r) {
    const radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + w, y, x + w, y + h, radius);
    ctx.arcTo(x + w, y + h, x, y + h, radius);
    ctx.arcTo(x, y + h, x, y, radius);
    ctx.arcTo(x, y, x + w, y, radius);
    ctx.closePath();
  }

  function drawImageCover(ctx, img, x, y, w, h, radius = 16) {
    ctx.save();
    drawRoundedRectPath(ctx, x, y, w, h, radius);
    ctx.clip();
    const imgRatio = img.naturalWidth / Math.max(1, img.naturalHeight);
    const boxRatio = w / Math.max(1, h);
    let drawW = w;
    let drawH = h;
    let offsetX = x;
    let offsetY = y;
    if (imgRatio > boxRatio) {
      drawH = h;
      drawW = h * imgRatio;
      offsetX = x - (drawW - w) / 2;
    } else {
      drawW = w;
      drawH = w / imgRatio;
      offsetY = y - (drawH - h) * 0.25;
    }
    ctx.drawImage(img, offsetX, offsetY, drawW, drawH);
    ctx.restore();
  }

  function wrapCanvasText(ctx, text, maxWidth) {
    const clean = String(text || '').trim();
    if (!clean) return [];
    const lines = [];
    for (const paragraph of clean.split(/\n+/)) {
      let current = '';
      for (const ch of [...paragraph]) {
        const next = current + ch;
        if (ctx.measureText(next).width > maxWidth && current) {
          lines.push(current);
          current = ch === ' ' ? '' : ch;
        } else {
          current = next;
        }
      }
      if (current) lines.push(current);
    }
    return lines;
  }

  function downloadCanvasPng(canvas, filename) {
    return new Promise((resolve, reject) => {
      canvas.toBlob(blob => {
        if (!blob) {
          reject(new Error('画布导出失败，请稍后重试'));
          return;
        }
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1500);
        resolve();
      }, 'image/png');
    });
  }

  async function resolveOriginalSrc(resObj) {
    const cached = getCachedAssetUrl(resObj, resObj.original_image_url);
    if (cached) return cached;
    if (resObj.original_image_url && !resObj.is_demo) {
      const fetched = await fetchPrivateImage(resObj, resObj.original_image_url, state.accessToken);
      if (fetched) return fetched;
    }
    return state.previewUrl || '';
  }

  async function resolvePlanSrc(resObj, plan) {
    if (!plan || plan.image_status !== 'ready' || !plan.image_url) return '';
    const cached = getCachedAssetUrl(resObj, plan.image_url);
    if (cached) return cached;
    if (!resObj.is_demo) {
      return fetchPrivateImage(resObj, plan.image_url, state.accessToken);
    }
    return plan.image_url;
  }

  async function downloadSinglePlanImage(plan) {
    const resObj = state.result;
    if (!resObj || !plan || plan.image_status !== 'ready') return;
    $('#export-error').textContent = '';
    try {
      const src = await resolvePlanSrc(resObj, plan);
      if (!src) throw new Error('效果图尚未加载完成，请稍后重试');
      const response = await fetch(src);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `styleai-${plan.plan_id}.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      sendEvent('image_downloaded', plan.plan_id);
    } catch (err) {
      $('#export-error').textContent = err?.message || '图片保存失败，请重试。';
    }
  }

  async function exportComparisonCard() {
    const resObj = state.result;
    if (!resObj) return;
    const plan = (resObj.plans || [])[state.selectedPlanIndex] || resObj.plans?.[0];
    if (!plan) return;

    const errEl = $('#export-error');
    const btn = $('#export-comparison-btn');
    errEl.textContent = '';
    btn.disabled = true;
    const origText = btn.textContent;
    btn.textContent = '合成中…';

    try {
      await waitForFonts();
      const [origSrc, afterSrc] = await Promise.all([
        resolveOriginalSrc(resObj),
        resolvePlanSrc(resObj, plan),
      ]);
      const [origImg, afterImg] = await Promise.all([
        loadImageElement(origSrc),
        loadImageElement(afterSrc),
      ]);

      const W = 1440;
      const pad = 64;
      const gap = 36;
      const cardW = (W - pad * 2 - gap) / 2;
      const imgH = Math.round(cardW * 1.18);

      const measureCanvas = document.createElement('canvas');
      const mctx = measureCanvas.getContext('2d');
      mctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
      const whyLines = wrapCanvasText(mctx, plan.reason || '', W - pad * 2 - 48);

      const headerH = 142;
      const captionH = 56;
      const summaryBoxH = 110 + whyLines.length * 36;
      const footerH = 74;
      const H = pad + headerH + captionH + imgH + 34 + summaryBoxH + footerH + pad;

      const canvas = document.createElement('canvas');
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext('2d');

      ctx.fillStyle = '#FAF8F3';
      ctx.fillRect(0, 0, W, H);

      ctx.fillStyle = '#78746C';
      ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText('STYLE AI · PERSONAL MAKEOVER COMPARISON', pad, pad + 26);

      const tierZh = PLAN_TIER_META[plan.plan_id]?.zh || '改造方案';
      ctx.fillStyle = '#1A1A1A';
      ctx.font = '600 50px "Noto Serif SC", "Cormorant Garamond", Georgia, serif';
      ctx.fillText(`${tierZh} · ${plan.name}`, pad, pad + 88);

      ctx.fillStyle = '#6B7B58';
      ctx.font = '500 24px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(plan.design_intent || '', pad, pad + 126);

      const imgTop = pad + headerH + captionH;

      ctx.fillStyle = '#78746C';
      ctx.font = '600 20px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText('BEFORE · 当前照片', pad, imgTop - 18);
      ctx.fillStyle = '#6B7B58';
      ctx.fillText(`AFTER · ${plan.name}`, pad + cardW + gap, imgTop - 18);

      drawImageCover(ctx, origImg, pad, imgTop, cardW, imgH, 20);
      drawImageCover(ctx, afterImg, pad + cardW + gap, imgTop, cardW, imgH, 20);

      ctx.strokeStyle = '#E7E3DA';
      ctx.lineWidth = 2;
      drawRoundedRectPath(ctx, pad, imgTop, cardW, imgH, 20);
      ctx.stroke();
      drawRoundedRectPath(ctx, pad + cardW + gap, imgTop, cardW, imgH, 20);
      ctx.stroke();

      const boxY = imgTop + imgH + 34;
      ctx.fillStyle = '#FFFFFF';
      drawRoundedRectPath(ctx, pad, boxY, W - pad * 2, summaryBoxH, 18);
      ctx.fill();
      ctx.strokeStyle = '#E7E3DA';
      ctx.stroke();

      const details = plan.component_details || {};
      const compSummary = [
        details.hairstyle?.name ? `发型：${details.hairstyle.name}` : '',
        details.eyewear?.name ? `镜框：${details.eyewear.name}` : '',
        details.outfit?.name ? `上衣：${details.outfit.name}` : '',
      ].filter(Boolean).join('   |   ');

      ctx.fillStyle = '#1A1A1A';
      ctx.font = '600 23px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(compSummary, pad + 26, boxY + 48);

      ctx.fillStyle = '#3D3B37';
      ctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
      whyLines.forEach((line, idx) => {
        ctx.fillText(line, pad + 26, boxY + 94 + idx * 36);
      });

      ctx.fillStyle = '#78746C';
      ctx.font = '400 18px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(AI_DISCLAIMER, pad, H - pad + 8);

      await downloadCanvasPng(canvas, `styleai-comparison-${plan.plan_id}.png`);
      sendEvent('comparison_downloaded', null);
    } catch (err) {
      errEl.textContent = err?.message || '导出高清对比图失败，请重试。';
    } finally {
      btn.textContent = origText;
      renderExportBar();
    }
  }

  async function exportDecisionCard() {
    const resObj = state.result;
    if (!resObj) return;
    const plans = Array.isArray(resObj.plans) ? resObj.plans : [];
    if (!plans.length) return;

    const errEl = $('#export-error');
    const btn = $('#export-decision-btn');
    errEl.textContent = '';
    btn.disabled = true;
    const origText = btn.textContent;
    btn.textContent = '合成中…';

    try {
      await waitForFonts();
      const origSrc = await resolveOriginalSrc(resObj);
      const origImg = origSrc ? await loadImageElement(origSrc).catch(() => null) : null;
      const planImgs = await Promise.all(
        plans.map(async p => {
          const src = await resolvePlanSrc(resObj, p);
          if (!src) return null;
          return loadImageElement(src).catch(() => null);
        })
      );

      const W = 1440;
      const pad = 56;
      const gap = 24;
      const colW = (W - pad * 2 - gap * 2) / 3;
      const imgH = Math.round(colW * 1.24);
      const headerH = 166;
      const cardTextH = 176;
      const footerH = 84;
      const H = pad + headerH + imgH + cardTextH + footerH + pad;

      const canvas = document.createElement('canvas');
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext('2d');

      ctx.fillStyle = '#FAF8F3';
      ctx.fillRect(0, 0, W, H);

      let titleX = pad;
      if (origImg) {
        drawImageCover(ctx, origImg, pad, pad + 6, 108, 128, 14);
        ctx.strokeStyle = '#DAD7D1';
        ctx.lineWidth = 2;
        drawRoundedRectPath(ctx, pad, pad + 6, 108, 128, 14);
        ctx.stroke();
        titleX = pad + 132;
      }

      ctx.fillStyle = '#6B7B58';
      ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText('STYLE AI · FRIEND VOTE CARD', titleX, pad + 34);

      ctx.fillStyle = '#1A1A1A';
      ctx.font = '600 44px "Noto Serif SC", "Cormorant Garamond", Georgia, serif';
      ctx.fillText('帮我挑一套？回复 1 / 2 / 3', titleX, pad + 90);

      ctx.fillStyle = '#78746C';
      ctx.font = '400 21px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText('左为当前参考照，下方三套按日常到突破拉开变化幅度', titleX, pad + 128);

      const cardTop = pad + headerH;
      plans.slice(0, 3).forEach((plan, idx) => {
        const x = pad + idx * (colW + gap);
        const cardH = imgH + cardTextH;
        const isRec = plan.plan_id === resObj.recommended_plan_id;
        const tier = PLAN_TIER_META[plan.plan_id] || { index: `0${idx + 1}`, zh: plan.plan_id };

        ctx.fillStyle = '#FFFFFF';
        drawRoundedRectPath(ctx, x, cardTop, colW, cardH, 18);
        ctx.fill();
        ctx.strokeStyle = isRec ? '#6B7B58' : '#E7E3DA';
        ctx.lineWidth = isRec ? 3 : 2;
        ctx.stroke();

        const img = planImgs[idx];
        if (img) {
          drawImageCover(ctx, img, x + 12, cardTop + 12, colW - 24, imgH - 12, 14);
        } else {
          ctx.fillStyle = '#EAE5DC';
          drawRoundedRectPath(ctx, x + 12, cardTop + 12, colW - 24, imgH - 12, 14);
          ctx.fill();
          ctx.fillStyle = '#78746C';
          ctx.font = '500 22px -apple-system, "PingFang SC", sans-serif';
          ctx.fillText('该套效果图未生成', x + 110, cardTop + imgH / 2);
        }

        ctx.fillStyle = isRec ? '#6B7B58' : '#1A1A1A';
        drawRoundedRectPath(ctx, x + 24, cardTop + 24, isRec ? 186 : 126, 38, 19);
        ctx.fill();
        ctx.fillStyle = '#FFFFFF';
        ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
        ctx.fillText(isRec ? `${idx + 1} · ${tier.zh} ★` : `${idx + 1} · ${tier.zh}`, x + 38, cardTop + 49);

        const textY = cardTop + imgH + 34;
        ctx.fillStyle = '#1A1A1A';
        ctx.font = '600 28px "Noto Serif SC", Georgia, serif';
        ctx.fillText(plan.name || tier.zh, x + 22, textY);

        ctx.fillStyle = '#6B7B58';
        ctx.font = '500 18px -apple-system, "PingFang SC", sans-serif';
        const headLines = wrapCanvasText(ctx, plan.design_intent || '', colW - 44).slice(0, 2);
        headLines.forEach((line, li) => {
          ctx.fillText(line, x + 22, textY + 36 + li * 26);
        });

        const hair = plan.component_details?.hairstyle?.name || '';
        const eye = plan.component_details?.eyewear?.name || '';
        ctx.fillStyle = '#78746C';
        ctx.font = '400 17px -apple-system, "PingFang SC", sans-serif';
        const compLine = [hair, eye].filter(Boolean).join(' · ');
        ctx.fillText(compLine.slice(0, 22), x + 22, cardTop + cardH - 22);
      });

      ctx.fillStyle = '#78746C';
      ctx.font = '400 18px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(AI_DISCLAIMER, pad, H - pad + 10);

      await downloadCanvasPng(canvas, `styleai-decision-card-${resObj.id || Date.now()}.png`);
      sendEvent('decision_card_downloaded', null);
    } catch (err) {
      errEl.textContent = err?.message || '导出好友决策卡失败，请重试。';
    } finally {
      btn.textContent = origText;
      renderExportBar();
    }
  }

  async function exportBarberCard() {
    const resObj = state.result;
    if (!resObj) return;
    const plan = (resObj.plans || [])[state.selectedPlanIndex] || resObj.plans?.[0];
    if (!plan) return;

    const errEl = $('#export-error');
    const btn = $('#export-barber-btn');
    errEl.textContent = '';
    btn.disabled = true;
    const origText = btn.textContent;
    btn.textContent = '合成中…';

    try {
      await waitForFonts();
      const planSrc = await resolvePlanSrc(resObj, plan);
      const planImg = planSrc ? await loadImageElement(planSrc).catch(() => null) : null;

      const W = 1080;
      const pad = 56;
      const innerW = W - pad * 2;
      const barber = plan.barber_card || {};
      const details = plan.component_details || {};
      const hairName = barber.title || details.hairstyle?.name || plan.name || '推荐发型';
      const feasStatus = getPlanFeasibilityStatus(plan);
      const feas = FEASIBILITY_META[feasStatus] || FEASIBILITY_META.needs_confirmation;
      const feasNote = getPlanFeasibilityNote(plan);

      const mCanvas = document.createElement('canvas');
      const mctx = mCanvas.getContext('2d');
      mctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';

      const blocks = BARBER_FIELDS.map(f => {
        const text = f.key === 'confirm'
          ? formatConfirmField(barber.confirm)
          : (barber[f.key] || '结合现场发质与理发师沟通确认。');
        const lines = wrapCanvasText(mctx, text, innerW - 48);
        const h = 64 + Math.max(1, lines.length) * 35;
        return { ...f, lines, h };
      });

      const feasLines = wrapCanvasText(mctx, feasNote, innerW - (planImg ? 320 : 48));
      const heroBoxH = planImg ? 340 : 140 + feasLines.length * 34;
      const blocksTotalH = blocks.reduce((acc, b) => acc + b.h + 16, 0);
      const headerH = 128;
      const footerH = 82;
      const H = pad + headerH + heroBoxH + 28 + blocksTotalH + footerH + pad;

      const canvas = document.createElement('canvas');
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext('2d');

      ctx.fillStyle = '#FAF8F3';
      ctx.fillRect(0, 0, W, H);

      ctx.fillStyle = '#6B7B58';
      ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText('STYLE AI · BARBER BRIEF / 理发师沟通卡', pad, pad + 26);

      ctx.fillStyle = '#1A1A1A';
      ctx.font = '600 46px "Noto Serif SC", "Cormorant Garamond", Georgia, serif';
      ctx.fillText(hairName, pad, pad + 88);

      const heroY = pad + headerH;
      ctx.fillStyle = '#FFFFFF';
      drawRoundedRectPath(ctx, pad, heroY, innerW, heroBoxH, 20);
      ctx.fill();
      ctx.strokeStyle = '#E7E3DA';
      ctx.lineWidth = 2;
      ctx.stroke();

      let infoX = pad + 28;
      if (planImg) {
        drawImageCover(ctx, planImg, pad + 20, heroY + 20, 250, heroBoxH - 40, 14);
        infoX = pad + 298;
      }

      ctx.fillStyle = '#E9EDE3';
      drawRoundedRectPath(ctx, infoX, heroY + 28, 240, 38, 19);
      ctx.fill();
      ctx.fillStyle = '#6B7B58';
      ctx.font = '600 19px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(feas.label, infoX + 20, heroY + 54);

      const tierZh = PLAN_TIER_META[plan.plan_id]?.zh || '改造方案';
      ctx.fillStyle = '#1A1A1A';
      ctx.font = '600 28px "Noto Serif SC", Georgia, serif';
      ctx.fillText(`${tierZh} · ${plan.name}`, infoX, heroY + 108);

      ctx.fillStyle = '#3D3B37';
      ctx.font = '400 23px -apple-system, "PingFang SC", sans-serif';
      feasLines.slice(0, 5).forEach((line, idx) => {
        ctx.fillText(line, infoX, heroY + 150 + idx * 34);
      });

      let curY = heroY + heroBoxH + 28;
      blocks.forEach(block => {
        ctx.fillStyle = block.full ? '#E9EDE3' : '#FFFFFF';
        drawRoundedRectPath(ctx, pad, curY, innerW, block.h, 16);
        ctx.fill();
        ctx.strokeStyle = block.full ? '#CFD9C2' : '#E7E3DA';
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.fillStyle = block.full ? '#6B7B58' : '#78746C';
        ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
        ctx.fillText(block.label, pad + 24, curY + 34);

        ctx.fillStyle = '#1A1A1A';
        ctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
        block.lines.forEach((line, li) => {
          ctx.fillText(line, pad + 24, curY + 72 + li * 35);
        });

        curY += block.h + 16;
      });

      ctx.fillStyle = '#78746C';
      ctx.font = '400 17px -apple-system, "PingFang SC", sans-serif';
      const discLines = wrapCanvasText(ctx, AI_DISCLAIMER, innerW);
      discLines.forEach((line, idx) => {
        ctx.fillText(line, pad, curY + 30 + idx * 24);
      });

      await downloadCanvasPng(canvas, `styleai-barber-card-${plan.plan_id}.png`);
      sendEvent('barber_card_downloaded', plan.plan_id);
    } catch (err) {
      errEl.textContent = err?.message || '导出理发师沟通卡失败，请重试。';
    } finally {
      btn.textContent = origText;
      renderExportBar();
    }
  }

  $('#export-comparison-btn').addEventListener('click', exportComparisonCard);
  $('#export-decision-btn').addEventListener('click', exportDecisionCard);
  $('#export-barber-btn').addEventListener('click', exportBarberCard);

  // ==================== COPY, DELETE, RESET & HISTORY DIALOG ====================
  function resetToHomeUpload() {
    state.run += 1;
    state.jobId = null;
    state.accessToken = null;
    state.hasInitializedSelection = false;
    state.viewedReportId = null;
    clearTimeout(state.timer);
    state.controller?.abort();
    state.controller = null;
    state.result = null;
    revokeAllBlobUrls();
    primaryCta.disabled = false;
    clearPhoto();
    show('home');
  }

  $('#retest-btn').addEventListener('click', resetToHomeUpload);

  $('#copy-btn').addEventListener('click', async () => {
    const resObj = state.result;
    if (!resObj?.plans) return;
    const diagSummary = resObj.diagnosis?.summary ? `【当前诊断】\n${resObj.diagnosis.summary}\n\n` : '';
    const planText = resObj.plans
      .map(plan => {
        const tier = PLAN_TIER_META[plan.plan_id]?.zh || plan.plan_id;
        const details = plan.component_details || {};
        const isRec = plan.plan_id === resObj.recommended_plan_id ? ' ★主推' : '';
        const feasStatus = getPlanFeasibilityStatus(plan);
        const feasNote = getPlanFeasibilityNote(plan);
        return [
          `【${tier} · ${plan.name}${isRec}】`,
          plan.reason,
          `发型：${details.hairstyle?.name || '-'} / 镜框：${details.eyewear?.name || '-'} / 上衣：${details.outfit?.name || '-'}`,
          `可行性：${FEASIBILITY_META[feasStatus]?.label || ''}（${feasNote}）`,
        ].join('\n');
      })
      .join('\n\n');

    await navigator.clipboard?.writeText(`${diagSummary}${planText}`);
    $('#copy-btn').textContent = '已复制摘要';
    setTimeout(() => {
      $('#copy-btn').textContent = '复制文字摘要';
    }, 1500);
  });

  $('#copy-barber-btn').addEventListener('click', async () => {
    const plan = (state.result?.plans || [])[state.selectedPlanIndex];
    if (!plan) return;
    const barber = plan.barber_card || {};
    const hairName = barber.title || plan.component_details?.hairstyle?.name || plan.name;
    const text = [
      `【理发师沟通卡 · ${hairName}】`,
      `顶部：${barber.top || ''}`,
      `两侧：${barber.sides || ''}`,
      `前额/刘海：${barber.fringe || ''}`,
      `后部：${barber.back || ''}`,
      `日常打理：${barber.styling || ''}`,
      `到店确认：\n${formatConfirmField(barber.confirm)}`,
    ].join('\n');
    await navigator.clipboard?.writeText(text);
    $('#copy-barber-btn').textContent = '已复制话术';
    setTimeout(() => {
      $('#copy-barber-btn').textContent = '复制理发师话术';
    }, 1500);
  });

  $('#delete-result').addEventListener('click', async () => {
    const current = state.result;
    if (!current || current.is_demo) return;
    const targetId = current.id;
    const token = state.accessToken;
    const delError = $('#delete-error');
    const delBtn = $('#delete-result');
    delError.textContent = '';

    if (!targetId || !JOB_ID_RE.test(targetId) || !token) {
      delError.textContent = '缺少有效的任务凭据，无法确认删除。';
      return;
    }

    delBtn.disabled = true;
    try {
      const base = await ensureApiBase();
      const res = await fetch(`${base}/api/jobs/${encodeURIComponent(targetId)}`, {
        method: 'DELETE',
        headers: authHeaders(token),
      });
      if (res.status === 200 || res.status === 404) {
        removeHistoryEntry(targetId);
        resetToHomeUpload();
        return;
      }
      const body = await safeJson(res).catch(() => ({}));
      throw new Error(body.detail || `删除失败（HTTP ${res.status}）`);
    } catch (err) {
      delError.textContent = `${err?.message || '网络异常'}，本地历史已保留以便重试。`;
    } finally {
      delBtn.disabled = false;
    }
  });

  const dialog = $('#history-dialog');
  async function openHistoryEntry(entry) {
    const errEl = $('#history-error');
    errEl.textContent = '';
    try {
      const base = await ensureApiBase();
      const res = await fetch(`${base}/api/results/${encodeURIComponent(entry.id)}`, {
        headers: authHeaders(entry.access_token),
        cache: 'no-store',
      });
      if (res.status === 404 || res.status === 403) {
        removeHistoryEntry(entry.id);
        renderHistory();
        errEl.textContent = '该历史报告已过期或已从服务端删除，已自动从列表移除。';
        return;
      }
      const payload = await safeJson(res);
      if (!res.ok) {
        throw new Error(payload.detail || `加载报告失败（HTTP ${res.status}）`);
      }

      state.run += 1;
      clearTimeout(state.timer);
      state.controller?.abort();
      state.controller = null;
      state.jobId = null;
      revokeAllBlobUrls();

      state.accessToken = entry.access_token;
      state.result = payload;
      state.hasInitializedSelection = true;
      const recIdx = (payload.plans || []).findIndex(p => p.plan_id === payload.recommended_plan_id);
      state.selectedPlanIndex = recIdx >= 0 ? recIdx : 0;

      renderFullResults();
      prefetchReadyAssets(payload);
      dialog.close();
      show('results');
      if (state.viewedReportId !== payload.id) {
        state.viewedReportId = payload.id;
        sendEvent('report_viewed', null);
      }
    } catch (err) {
      errEl.textContent = err?.message || '无法连接服务端读取该报告，请稍后重试。';
    }
  }

  function renderHistory() {
    const history = loadHistory();
    const listEl = $('#history-list');
    if (!history.length) {
      listEl.innerHTML = '<p class="empty-state">暂无 24 小时内的历史改造记录，上传一张正面照体验吧。</p>';
      return;
    }
    listEl.innerHTML = history
      .map(item => {
        const createdText = formatDateTime(item.created_at) || '最近分析';
        const expText = item.expires_at ? ` · 有效期至 ${formatDateTime(item.expires_at)}` : '';
        return `
          <button class="history-row" data-id="${escapeHtml(item.id)}" type="button">
            <div>
              <b>男士改造报告 #${escapeHtml(item.id.slice(0, 6))}</b>
              <span>创建于 ${escapeHtml(createdText + expText)}</span>
            </div>
            <span class="arrow-circle">→</span>
          </button>`;
      })
      .join('');

    listEl.querySelectorAll('.history-row').forEach(row => {
      row.addEventListener('click', () => {
        const found = history.find(entry => entry.id === row.dataset.id);
        if (found) openHistoryEntry(found);
      });
    });
  }

  $('#history-button').addEventListener('click', () => {
    $('#history-error').textContent = '';
    renderHistory();
    dialog.showModal();
  });
  $('#close-history').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });

  // Boot
  ensureApiBase();
  refreshHistoryBadge();
  syncUploadStudioUI();
})();
