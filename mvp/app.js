(() => {
  const DEFAULT_LOCAL_API = 'http://127.0.0.1:8000';
  const HISTORY_KEY = 'style-ai-history-v3';
  const JOB_ID_RE = /^[a-f0-9]{32}$/i;
  const MAX_POLL_DURATION_MS = 180000;
  const MAX_TRANSIENT_ERRORS = 3;

  const POSITION_ZH = {
    most_suitable: '最适合你 · PRIMARY',
    more_mature: '轻熟进阶 · MATURE',
    softer_relaxed: '松弛亲和 · RELAXED',
    exploration: '风格探索 · EXPLORE',
  };

  const FACE_SHAPE_ZH = {
    oval: '鹅蛋脸',
    round: '偏圆润脸型',
    square: '方正下颌',
    oblong: '修长脸型',
    heart: '心形轮廓',
    square_oval: '方圆适中',
  };

  const LEVEL_ZH = {
    low: '偏柔和',
    subtle: '轻柔',
    soft: '柔和',
    medium: '均衡适中',
    medium_high: '适中偏强',
    high: '立体鲜明',
    strong: '存在感强',
  };

  const HAIR_LENGTH_ZH = {
    short: '短发',
    medium: '中短发',
    long: '中长发',
  };

  const LIMITATION_ZH = {
    warm_lighting: '暖色室内光可能轻微影响肤色冷暖判断',
    no_full_body: '仅半身/面部入镜，穿搭比例按头肩比推算',
  };

  const COMPONENT_CATEGORY_ZH = {
    hairstyle: '发型设计',
    hair_color: '推荐发色',
    eyewear: '镜框修饰',
    outfit: '核心穿搭',
  };

  const COMPONENT_ZH = {
    korean_layered_middle_part: '韩系轻层次中分',
    soft_curtain: '柔和八字刘海',
    light_choppy_fringe: '轻薄碎刘海',
    textured_side_part: '纹理三七侧分',
    soft_exposed_forehead: '自然露额短发',
    classic_side_part: '经典二八侧分',
    long_korean_layers: '韩系中长层次发',
    relaxed_middle_part: '松弛感自然中分',
    soft_wavy_layers: '微卷松弛层次发',
    short_textured_crop: '清爽纹理短碎发',
    clean_short_layers: '利落层次短发',
    clean_middle_part: '利落净面中分',
    controlled_side_part: '克制收拢侧分',
    minimal_short_cut: '极简干练短发',
    soft_middle_part: '柔和蓬松中分',
    light_wavy_fringe: '空气微卷刘海',
    natural_layers: '自然顺滑层次发',
    textured_exposed_forehead: '立体露额纹理发',
    sharp_short_layers: '利落锋感短层次',
    wet_texture_part: '微湿感线条分界',
    soft_slick_back: '柔和半背头',
    clean_exposed_forehead: '干净露额绅士短发',
    natural_black: '自然黑发',
    deep_brown: '深棕发色',
    soft_dark_brown: '柔和暗棕',
    dark_brown: '低调深褐',
    cool_black: '冷调黑茶',
    deep_ash_brown: '深灰棕',
    soft_black: '雾感柔黑',
    natural_brown: '自然暖棕',
    muted_brown: '低饱和雾棕',
    blue_black: '蓝调冷黑',
    dark_ash: '暗灰冷棕',
    thin_gunmetal_soft_square: '枪灰细框方圆镜',
    clear_gray_frame: '透灰轻感镜框',
    none: '无镜框（清爽露眉眼）',
    thin_rectangular_titanium: '极细钛金属矩形镜',
    gunmetal_frame: '枪灰半正式镜框',
    browline: '经典眉线框眼镜',
    thin_silver_round_square: '细银圆方框眼镜',
    transparent_gray: '透明灰板材框',
    light_titanium: '轻量原色钛框',
    simple_thin_frame: '简约细金属镜框',
    thin_titanium: '极简钛金属细框',
    frameless: '无框轻量眼镜',
    minimal_rectangular: '极简窄矩形镜框',
    transparent_frame: '透明清爽镜框',
    thin_round_square: '细边微圆方框',
    light_silver: '浅银细边镜框',
    dark_rectangular: '深色窄框造型镜',
    sharp_metal_frame: '棱角金属镜框',
    fashion_browline: '先锋感眉线镜框',
    thin_gold_titanium: '细金钛金属镜框',
    classic_rectangular: '经典窄长方框镜',
    clean_gray_white: '灰白清爽叠穿',
    minimal_navy: '极简藏青衬衫领',
    light_knit: '浅色细针织衫',
    structured_charcoal: '炭灰挺括外套',
    clean_navy: '利落深蓝休闲西装',
    knit_polo: '质感针织 Polo',
    cream_olive_relaxed: '米白橄榄绿松弛叠穿',
    cardigan_layers: '宽松开衫层次穿搭',
    muted_blue_oxford: '低饱和蓝牛津纺衬衫',
    plain_white_tshirt: '重磅纯白圆领 T 恤',
    navy_sweatshirt: '藏青简约卫衣',
    simple_jacket: '干净短款轻夹克',
    black_white_clean: '黑白极简利落内搭',
    charcoal_overshirt: '炭灰挺括衬衫式外套',
    dark_navy_knit: '深藏青高密针织',
    soft_cream_knit: '奶白柔软圆领针织',
    cardigan: '温和宽松针织开衫',
    muted_blue_shirt: '雾霾蓝柔软衬衫',
    dark_jacket: '暗色立体短夹克',
    charcoal_layered: '深灰多层次叠穿',
    deep_blue_street: '深蓝廓形潮流外套',
    navy_blazer: '经典藏青单西外套',
    tailored_trousers: '垂感合体西装领型穿搭',
  };

  const HAIR_COLOR_HEX = {
    natural_black: '#1F1E1D',
    deep_brown: '#3B2B23',
    soft_dark_brown: '#4A382E',
    dark_brown: '#352720',
    cool_black: '#1C2026',
    deep_ash_brown: '#46423E',
    soft_black: '#2A2927',
    natural_brown: '#5A4130',
    muted_brown: '#56493F',
    blue_black: '#1A2332',
    dark_ash: '#3A3B3E',
  };

  const DIRECTION_PALETTES = {
    korean_clean: [
      { name: '云感奶白', hex: '#F3F1EC' },
      { name: '雾感浅灰', hex: '#CFCBC4' },
      { name: '静谧藏青', hex: '#2F3E52' },
      { name: '冷调枪灰', hex: '#686D73' },
      { name: '柔木米褐', hex: '#B9ADA0' },
    ],
    smart_mature: [
      { name: '深炭羊毛', hex: '#2E3033' },
      { name: '午夜深蓝', hex: '#233142' },
      { name: '暖岩灰褐', hex: '#8A8379' },
      { name: '象牙白衬衫', hex: '#F2EFE9' },
      { name: '深棕皮革', hex: '#4B362A' },
    ],
    city_boy: [
      { name: '燕麦米白', hex: '#EAE4D7' },
      { name: '苔藓橄榄', hex: '#7A8B60' },
      { name: '牛津雾蓝', hex: '#6F7F98' },
      { name: '原木卡其', hex: '#C2B299' },
      { name: '炭灰卫衣', hex: '#4B4D4F' },
    ],
    fresh_casual: [
      { name: '纯净棉白', hex: '#F7F6F2' },
      { name: '学院藏青', hex: '#2B3B54' },
      { name: '鼠尾草绿', hex: '#A7B39F' },
      { name: '清爽浅灰', hex: '#D6D4CE' },
      { name: '暖沙米色', hex: '#CBBFA9' },
    ],
    minimalist: [
      { name: '曜石纯黑', hex: '#1B1B1B' },
      { name: '建筑冷灰', hex: '#7E8082' },
      { name: '极简骨白', hex: '#F0EEE9' },
      { name: '深海暗蓝', hex: '#242D38' },
      { name: '冷钛银灰', hex: '#B4B7BA' },
    ],
    soft_gentle: [
      { name: '暖杏羊绒', hex: '#EFE6D8' },
      { name: '烟粉灰棕', hex: '#C9A7A1' },
      { name: '雾霾浅蓝', hex: '#8FA1B3' },
      { name: '燕麦驼色', hex: '#C4B199' },
      { name: '柔和摩卡', hex: '#6E5D52' },
    ],
    urban_edgy: [
      { name: '暗夜机能黑', hex: '#18191B' },
      { name: '工业铁灰', hex: '#46494E' },
      { name: '赤陶焦棕', hex: '#C9765E' },
      { name: '冷钢深蓝', hex: '#2B394A' },
      { name: '水泥冷白', hex: '#DCDAD5' },
    ],
    classic_refined: [
      { name: '萨维尔藏青', hex: '#1F2D40' },
      { name: '法兰绒灰', hex: '#656668' },
      { name: '香槟象牙', hex: '#F3EEE3' },
      { name: '复古橄榄', hex: '#6B7556' },
      { name: '琥珀金棕', hex: '#7D583A' },
    ],
  };

  const DEMO_RESULT = {
    id: 'demo-preview',
    is_demo: true,
    goal: '让 AI 推荐',
    strength: 3,
    profile: {
      face: { shape: 'square_oval', jaw_presence: 'medium', cheekbone_presence: 'medium' },
      features: {
        visual_weight: 'medium_high',
        contrast: 'high',
        softness: 'medium',
        brow_presence: 'strong',
        eye_presence: 'strong',
      },
      hair: {
        density: 'high',
        texture: 'straight_slight_wave',
        length: 'medium',
        current_style: '自然蓬松中短发',
      },
      photo_quality: { lighting: '柔和自然光', angle: 'front', confidence: 0.88 },
      limitations: ['示例报告演示：上传你的正脸照片即可生成专属真实诊断'],
    },
    plans: [
      {
        style_id: 'korean_clean',
        name: '韩系 Clean',
        position: 'most_suitable',
        score: 0.92,
        components: {
          hairstyle: 'korean_layered_middle_part',
          hair_color: 'natural_black',
          eyewear: 'thin_gunmetal_soft_square',
          outfit: 'clean_gray_white',
        },
        keywords: ['清爽', '少年感', '精致', '高适配'],
        reason: '你的发量充沛、眉眼重心清晰，轻层次中分既能修饰额角比例，又能放大干净利落的第一眼印象。',
        image_url: null,
      },
      {
        style_id: 'smart_mature',
        name: '轻熟利落',
        position: 'more_mature',
        score: 0.86,
        components: {
          hairstyle: 'textured_side_part',
          hair_color: 'deep_brown',
          eyewear: 'thin_rectangular_titanium',
          outfit: 'structured_charcoal',
        },
        keywords: ['成熟', '结构感', '可靠', '通勤质感'],
        reason: '在保留方圆适中轮廓的基础上适度露额，配合挺括肩线与极细钛架，强化沉稳可靠的轻熟气场。',
        image_url: null,
      },
      {
        style_id: 'city_boy',
        name: 'City Boy',
        position: 'softer_relaxed',
        score: 0.81,
        components: {
          hairstyle: 'relaxed_middle_part',
          hair_color: 'soft_dark_brown',
          eyewear: 'transparent_gray',
          outfit: 'cream_olive_relaxed',
        },
        keywords: ['松弛', '文艺', '自然层次', '低攻击性'],
        reason: '用米白与橄榄绿的低饱和叠穿中和面部高对比度，透明灰板材镜框带来轻松自然的松弛氛围。',
        image_url: null,
      },
      {
        style_id: 'urban_edgy',
        name: '都市酷感',
        position: 'exploration',
        score: 0.73,
        components: {
          hairstyle: 'textured_exposed_forehead',
          hair_color: 'cool_black',
          eyewear: 'dark_rectangular',
          outfit: 'dark_jacket',
        },
        keywords: ['先锋', '锋利', '时髦', '风格突破'],
        reason: '顺应高对比度与立体眉眼，加入受控的冷调黑发与窄框造型镜，适合想要明显突破日常印象的场合。',
        image_url: null,
      },
    ],
  };

  const state = {
    apiBase: window.location.protocol === 'file:' ? DEFAULT_LOCAL_API : '',
    apiProbed: window.location.protocol === 'file:',
    file: null,
    previewUrl: '',
    jobId: null,
    activeHistoryId: null,
    result: null,
    selectedPlanIndex: 0,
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

  function translateComponent(value) {
    if (!value) return '待定';
    return COMPONENT_ZH[value] || String(value).replace(/_/g, ' ');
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
    const errEl = $('#form-error');
    if (errEl) errEl.textContent = '';
  }

  function show(screenName) {
    screens().forEach(el => el.classList.toggle('is-active', el.dataset.screen === screenName));
    window.scrollTo({ top: 0, behavior: 'smooth' });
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

  function syncUploadStudioUI() {
    const hasPhoto = Boolean(state.file);
    dropzone.hidden = hasPhoto;
    studioConfig.hidden = !hasPhoto;
    primaryCtaText.textContent = hasPhoto ? '开始个人风格分析' : '选择照片开始风格分析';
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

  $('#strength').addEventListener('input', event => {
    const val = Number(event.target.value);
    const labels = ['自然微调', '轻微改变', '自然克制', '明显焕新', '大胆探索'];
    $('#strength-label').textContent = `${labels[val - 1] || '自然克制'} · ${val}/5`;
  });

  primaryCta.addEventListener('click', () => {
    if (!state.file) {
      input.click();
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

  function openDemoReport() {
    clearErrors();
    state.result = DEMO_RESULT;
    state.activeHistoryId = null;
    state.selectedPlanIndex = 0;
    render();
    show('results');
  }

  $('#demo-report-btn')?.addEventListener('click', openDemoReport);
  $('#hero-demo-link')?.addEventListener('click', openDemoReport);

  // ==================== JOB LIFECYCLE & POLLING ====================
  function updateProgress(status) {
    const stage = status.stage || 'analyzing';
    const stageIndex = { queued: 0, analyzing: 1, matching: 2, generating_images: 3, ready: 3, error: 0 }[stage] ?? 1;
    const raw = Number(status.progress || 0);
    const width = stage === 'ready' ? 100 : Math.max(14, Math.min(95, raw || [14, 38, 68, 86][stageIndex]));
    const bar = $('#progress');
    if (bar) bar.style.width = `${width}%`;

    const copy = {
      queued: ['已接收人像照片', '正在校验图像尺寸与方向信息'],
      analyzing: ['正在提取面部与发质特征', '客观读取脸型轮廓、五官视觉量感与对比度'],
      matching: ['正在动态组合 4 组方案', '从 8 大风格体系中筛选差异化造型与配色'],
      generating_images: ['正在渲染风格效果图', '为每个方向合成形象参考'],
      ready: ['诊断报告已生成', '正在为你展开个人风格画册'],
      error: ['分析中断', status.error || '请检查服务配置后重试'],
    }[stage] || ['正在分析你的照片', '请稍候'];

    $('#loading-title').textContent = copy[0];
    $('#loading-subtitle').textContent = copy[1];

    document.querySelectorAll('.step-indicators span').forEach((step, idx) => {
      step.classList.toggle('done', idx < stageIndex);
      step.classList.toggle('active', idx === stageIndex);
    });
  }

  function fail(reason, run = state.run) {
    if (run !== state.run || reason?.name === 'AbortError') return;
    clearTimeout(state.timer);
    state.controller = null;
    state.jobId = null;
    primaryCta.disabled = false;
    show('home');
    formError.textContent = reason?.message || '分析失败，请检查后端服务状态后重试。';
    $('#upload-studio')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  async function poll(jobId, run, controller, startedAt, transientErrors = 0) {
    if (run !== state.run) return;
    if (Date.now() - startedAt > MAX_POLL_DURATION_MS) {
      throw new Error('分析等待超时，请稍后重试。');
    }

    const base = await ensureApiBase();
    let statusResponse;
    try {
      statusResponse = await fetch(`${base}/api/jobs/${encodeURIComponent(jobId)}`, { signal: controller.signal });
    } catch (netErr) {
      if (netErr?.name === 'AbortError') return;
      if (transientErrors < MAX_TRANSIENT_ERRORS) {
        state.timer = setTimeout(
          () => poll(jobId, run, controller, startedAt, transientErrors + 1).catch(err => fail(err, run)),
          1800
        );
        return;
      }
      throw new Error('无法连接后端服务（请确认 8000 端口服务已启动）。');
    }

    if (!statusResponse.ok) {
      if (statusResponse.status >= 500 && transientErrors < MAX_TRANSIENT_ERRORS) {
        state.timer = setTimeout(
          () => poll(jobId, run, controller, startedAt, transientErrors + 1).catch(err => fail(err, run)),
          1800
        );
        return;
      }
      const errBody = await safeJson(statusResponse).catch(() => ({}));
      throw new Error(errBody.detail || `获取任务状态失败（HTTP ${statusResponse.status}）`);
    }

    const status = await safeJson(statusResponse);
    if (run !== state.run) return;
    updateProgress(status);

    if (status.status === 'completed') {
      const resultResponse = await fetch(`${base}/api/results/${encodeURIComponent(jobId)}`, { signal: controller.signal });
      const resultPayload = await safeJson(resultResponse);
      if (!resultResponse.ok) {
        throw new Error(resultPayload.detail || '无法读取诊断结果');
      }
      state.result = resultPayload;
      state.selectedPlanIndex = 0;
      state.jobId = null;
      primaryCta.disabled = false;
      state.activeHistoryId = saveHistory(resultPayload);
      refreshHistoryBadge();
      render();
      show('results');
      return;
    }

    if (status.status === 'cancelled') {
      primaryCta.disabled = false;
      show('home');
      return;
    }

    if (status.status === 'failed') {
      throw new Error(status.error || '分析失败，请重试。');
    }

    state.timer = setTimeout(
      () => poll(jobId, run, controller, startedAt, 0).catch(err => fail(err, run)),
      1100
    );
  }

  async function startAnalysis() {
    if (!state.file || primaryCta.disabled) return;
    clearErrors();
    primaryCta.disabled = true;
    state.run += 1;
    const run = state.run;
    const controller = new AbortController();
    state.controller = controller;
    updateProgress({ stage: 'queued', progress: 12 });
    show('loading');

    const data = new FormData();
    data.append('photo', state.file);
    data.append('goal', document.querySelector('.goal-pill.active')?.dataset.goal || '让 AI 推荐');
    data.append('strength', $('#strength').value);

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
      if (!payload.job_id) {
        throw new Error('服务端未返回有效的任务 ID');
      }
      state.jobId = payload.job_id;
      await poll(payload.job_id, run, controller, Date.now(), 0);
    } catch (reason) {
      fail(reason, run);
    }
  }

  function cancelAnalysis() {
    const activeJobId = state.jobId;
    state.run += 1;
    state.jobId = null;
    clearTimeout(state.timer);
    state.controller?.abort();
    state.controller = null;
    primaryCta.disabled = false;

    if (activeJobId && JOB_ID_RE.test(activeJobId)) {
      ensureApiBase().then(base => {
        fetch(`${base}/api/jobs/${encodeURIComponent(activeJobId)}/cancel`, { method: 'POST' }).catch(() => {});
      });
    }
    show('home');
  }

  $('#cancel-btn').addEventListener('click', cancelAnalysis);

  // ==================== RESULTS RENDERING & INTERACTIVE LOOKBOOK ====================
  function assetUrl(url) {
    if (!url || typeof url !== 'string') return '';
    if (url.startsWith('http://') || url.startsWith('https://')) return url;
    if (url.startsWith('/')) return state.apiBase + url;
    return '';
  }

  function buildProfileTags(profile) {
    if (!profile || typeof profile !== 'object') return [];
    const tags = [];
    const shape = profile.face?.shape;
    if (shape && FACE_SHAPE_ZH[shape]) tags.push(`脸型 · ${FACE_SHAPE_ZH[shape]}`);

    const vw = profile.features?.visual_weight;
    if (vw && LEVEL_ZH[vw]) tags.push(`五官量感 · ${LEVEL_ZH[vw]}`);

    const contrast = profile.features?.contrast;
    if (contrast && LEVEL_ZH[contrast]) tags.push(`面部对比度 · ${LEVEL_ZH[contrast]}`);

    const density = profile.hair?.density;
    if (density && LEVEL_ZH[density]) tags.push(`发量基础 · ${LEVEL_ZH[density]}`);

    const hLen = profile.hair?.length;
    if (hLen && HAIR_LENGTH_ZH[hLen]) tags.push(`当前发长 · ${HAIR_LENGTH_ZH[hLen]}`);

    const conf = Number(profile.photo_quality?.confidence);
    if (!Number.isNaN(conf) && conf > 0) tags.push(`识别置信度 · ${Math.round(conf * 100)}%`);
    return tags;
  }

  function buildProfileSummary(profile) {
    if (!profile || typeof profile !== 'object') {
      return '基于面部轮廓、视觉重心与发质条件综合生成的 4 组差异化风格坐标。';
    }
    const rawLims = Array.isArray(profile.limitations) ? profile.limitations : [];
    const notes = rawLims.map(item => LIMITATION_ZH[item] || String(item).trim()).filter(Boolean);
    const curHair = profile.hair?.current_style ? `当前发型观察：${profile.hair.current_style}。` : '';
    const noteText = notes.length ? ` 备注：${notes.join('；')}。` : '';
    return `${curHair || '已提取面部轮廓与五官视觉重心。'}${noteText}`;
  }

  function getCardEmblemSvg(index) {
    const svgs = [
      `<svg viewBox="0 0 64 64" width="54" height="54" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="32" cy="24" r="11"/><path d="M16 52c2.5-9.5 9-14 16-14s13.5 4.5 16 14"/></svg>`,
      `<svg viewBox="0 0 64 64" width="54" height="54" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="12" y="24" width="16" height="12" rx="3"/><rect x="36" y="24" width="16" height="12" rx="3"/><path d="M28 29h8M20 46l12-6 12 6"/></svg>`,
      `<svg viewBox="0 0 64 64" width="54" height="54" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M20 18c6-4 18-4 24 0M16 32c8-5 24-5 32 0M22 46c5-3 15-3 20 0"/></svg>`,
      `<svg viewBox="0 0 64 64" width="54" height="54" fill="none" stroke="currentColor" stroke-width="1.4"><polygon points="32,12 50,32 32,52 14,32"/><circle cx="32" cy="32" r="5"/></svg>`,
    ];
    return svgs[index % svgs.length];
  }

  function getComponentIllustration(category, compId) {
    if (category === 'hair_color') {
      const hex = HAIR_COLOR_HEX[compId] || '#2D2926';
      return `<div style="width:46px;height:46px;border-radius:50%;background:${hex};border:3px solid #FAF8F3;box-shadow:0 4px 12px rgba(0,0,0,0.16)"></div>`;
    }
    if (category === 'eyewear') {
      if (compId === 'none') {
        return `<svg viewBox="0 0 64 40" width="56" height="36" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 20c5-5 13-5 18 0M34 20c5-5 13-5 18 0"/><circle cx="21" cy="22" r="2" fill="currentColor"/><circle cx="43" cy="22" r="2" fill="currentColor"/></svg>`;
      }
      if (compId.includes('round')) {
        return `<svg viewBox="0 0 64 40" width="58" height="36" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="20" cy="21" r="9"/><circle cx="44" cy="21" r="9"/><path d="M29 20h6M6 19l5 1M53 20l5-1"/></svg>`;
      }
      return `<svg viewBox="0 0 64 40" width="58" height="36" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="10" y="13" width="18" height="14" rx="3"/><rect x="36" y="13" width="18" height="14" rx="3"/><path d="M28 19h8M5 17l5 1M54 18l5-1"/></svg>`;
    }
    if (category === 'hairstyle') {
      return `<svg viewBox="0 0 64 52" width="54" height="44" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M16 32c0-13 7-21 16-21s16 8 16 21"/><path d="M18 24c5-2 10-6 14-11 4 5 9 9 14 11"/><path d="M22 33c0 7 4.5 12 10 12s10-5 10-12"/></svg>`;
    }
    // outfit
    return `<svg viewBox="0 0 64 52" width="54" height="44" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M23 11l9 8 9-8 11 7-4 14-6-3v15H22V29l-6 3-4-14 11-7Z"/><path d="M32 19v25"/></svg>`;
  }

  function getComponentTip(category, compId) {
    if (category === 'hairstyle') {
      if (compId.includes('exposed_forehead') || compId.includes('slick')) {
        return '适度露出额头与眉骨线条，拉高面部纵向精气神。';
      }
      if (compId.includes('middle_part') || compId.includes('curtain')) {
        return '利用两侧自然弧度修饰颧骨与额角，保留蓬松空气感。';
      }
      return '保持顶部蓬松度与两侧干净利落，日常打理成本低。';
    }
    if (category === 'hair_color') {
      if (compId.includes('black')) return '保留原生质感与眉眼清晰度，无需漂染即可维持高级光泽。';
      return '低饱和棕灰调在室内低调自然，阳光下能柔和面部硬朗线条。';
    }
    if (category === 'eyewear') {
      if (compId === 'none') return '直接展现清晰眉眼优势，减少鼻梁与中庭的视觉负担。';
      return '镜框几何线条与脸型互补，自然聚焦中庭视觉重心。';
    }
    return '优先注重肩线合体度与面料垂坠感，全身上下的主色不超过 3 个。';
  }

  function renderActivePlanDetails() {
    const result = state.result;
    const plans = Array.isArray(result?.plans) ? result.plans : [];
    const activePlan = plans[state.selectedPlanIndex] || plans[0];
    if (!activePlan) return;

    $('#active-palette-title').textContent = `${activePlan.name} · 专属色盘`;
    $('#active-position-label').textContent = POSITION_ZH[activePlan.position] || 'CURATED';
    $('#atelier-title').textContent = `${activePlan.name} · 4 维组件执行清单`;

    const swatches = DIRECTION_PALETTES[activePlan.style_id] || DIRECTION_PALETTES.korean_clean;
    $('#dynamic-swatches').innerHTML = swatches
      .map(
        sw => `
          <div class="dyn-swatch">
            <i style="background:${escapeHtml(sw.hex)}"></i>
            <b>${escapeHtml(sw.name)}</b>
            <small>${escapeHtml(sw.hex)}</small>
          </div>`
      )
      .join('');

    const kws = Array.isArray(activePlan.keywords) ? activePlan.keywords : [];
    const extraPills = [...kws, activePlan.name, result.goal || '质感均衡']
      .filter(Boolean)
      .filter((v, idx, arr) => arr.indexOf(v) === idx)
      .slice(0, 5);

    $('#dynamic-keywords').innerHTML = extraPills
      .map((kw, idx) => `<span class="kw-pill p${idx % 5}">${escapeHtml(kw)}</span>`)
      .join('');

    const comps = activePlan.components || {};
    $('#atelier-grid').innerHTML = ['hairstyle', 'hair_color', 'eyewear', 'outfit']
      .filter(key => comps[key])
      .map((key, idx) => {
        const compId = comps[key];
        return `
          <div class="atelier-item">
            <div class="atelier-icon-box">${getComponentIllustration(key, compId)}</div>
            <small>0${idx + 1} · ${escapeHtml(COMPONENT_CATEGORY_ZH[key] || key)}</small>
            <b>${escapeHtml(translateComponent(compId))}</b>
            <p>${escapeHtml(getComponentTip(key, compId))}</p>
          </div>`;
      })
      .join('');
  }

  function render() {
    const result = state.result;
    if (!result) return;
    const plans = Array.isArray(result.plans) ? result.plans : [];
    const primary = plans[0];

    $('#results-eyebrow').textContent = result.is_demo
      ? 'DEMO PREVIEW · 示例风格诊断报告（上传照片可生成你的真实报告）'
      : 'YOUR PERSONAL RESULTS · 个人风格诊断报告';

    if (primary) {
      $('#primary-style-pill').textContent = `首选方向 · ${primary.name} · ${Math.round((primary.score || 0) * 100)}%`;
      $('#primary-vibes').textContent = (primary.keywords || []).join(' · ') || 'REFINED · VERSATILE · PERSONALIZED';
    }

    const tags = buildProfileTags(result.profile);
    $('#profile-tags').innerHTML = tags.map(t => `<span>${escapeHtml(t)}</span>`).join('');
    $('#profile-note').textContent = buildProfileSummary(result.profile);

    $('#delete-result').hidden = Boolean(result.is_demo);

    $('#plans-grid').innerHTML = plans
      .map((plan, idx) => {
        const isSelected = idx === state.selectedPlanIndex;
        const safeName = escapeHtml(plan.name || '风格方案');
        const posLabel = escapeHtml(POSITION_ZH[plan.position] || 'STYLE');
        const scoreNum = Math.round(Number(plan.score || 0) * 100);
        const resolvedImg = assetUrl(plan.image_url);
        const comps = plan.components || {};

        const visualContent = resolvedImg
          ? `<img src="${escapeHtml(resolvedImg)}" alt="${safeName}">`
          : `
            <div class="mood-canvas">
              <div class="mood-canvas-top">
                <span class="pos-tag">${posLabel}</span>
                <span class="score-badge">${scoreNum}</span>
              </div>
              <div class="mood-emblem">${getCardEmblemSvg(idx)}</div>
              <div class="mood-canvas-foot">
                ${escapeHtml(translateComponent(comps.hairstyle))} · ${escapeHtml(translateComponent(comps.outfit))}
              </div>
            </div>`;

        const compBadges = ['hairstyle', 'hair_color', 'eyewear', 'outfit']
          .filter(k => comps[k])
          .map(k => `<span>${escapeHtml(translateComponent(comps[k]))}</span>`)
          .join('');

        const noteHtml = plan.image_note
          ? `<small class="plan-error-note">${escapeHtml(plan.image_note)}</small>`
          : '';

        return `
          <article class="style-card ${isSelected ? 'is-selected' : ''}" data-plan-idx="${idx}" tabindex="0" role="button">
            <div class="card-visual tone-${idx % 4}">${visualContent}</div>
            <div class="card-body">
              <div class="card-index-row">
                <span>0${idx + 1} · ${posLabel}</span>
                <b>匹配度 ${scoreNum}%</b>
              </div>
              <h3>${safeName}</h3>
              <p class="card-reason">${escapeHtml(plan.reason || '')}</p>
              <div class="mini-comps">${compBadges}</div>
              <div class="card-footer-row">
                <span>${isSelected ? '当前查看色盘与单品' : '点击查看配色与拆解'}</span>
                <span class="arrow-circle">→</span>
              </div>
              ${noteHtml}
            </div>
          </article>`;
      })
      .join('');

    document.querySelectorAll('.style-card').forEach(card => {
      const activate = () => {
        state.selectedPlanIndex = Number(card.dataset.planIdx || 0);
        render();
      };
      card.addEventListener('click', activate);
      card.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          activate();
        }
      });
    });

    renderActivePlanDetails();
  }

  // ==================== ACTIONS & HISTORY ====================
  function loadHistory() {
    try {
      const parsed = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveHistory(resultObj) {
    const entryId = resultObj?.id || String(Date.now());
    const list = loadHistory().filter(item => String(item.id) !== String(entryId) && item.result?.id !== entryId);
    list.unshift({
      id: entryId,
      date: new Date().toLocaleString('zh-CN'),
      result: resultObj,
    });
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 10)));
    return entryId;
  }

  function resetToHomeUpload() {
    state.run += 1;
    state.jobId = null;
    state.activeHistoryId = null;
    clearTimeout(state.timer);
    state.controller?.abort();
    state.controller = null;
    state.result = null;
    primaryCta.disabled = false;
    clearPhoto();
    show('home');
  }

  $('#retest-btn').addEventListener('click', resetToHomeUpload);

  $('#copy-btn').addEventListener('click', async () => {
    if (!state.result?.plans) return;
    const text = state.result.plans
      .map(plan => {
        const comps = plan.components || {};
        const compLine = ['hairstyle', 'hair_color', 'eyewear', 'outfit']
          .filter(k => comps[k])
          .map(k => `${COMPONENT_CATEGORY_ZH[k]}：${translateComponent(comps[k])}`)
          .join(' / ');
        return `【${plan.name}】（匹配度 ${Math.round((plan.score || 0) * 100)}%）\n${plan.reason}\n造型拆解：${compLine}`;
      })
      .join('\n\n');
    await navigator.clipboard?.writeText(text);
    $('#copy-btn').textContent = '已复制摘要';
    setTimeout(() => {
      $('#copy-btn').textContent = '复制摘要';
    }, 1500);
  });

  $('#download-btn').addEventListener('click', () => {
    if (!state.result) return;
    const blobUrl = URL.createObjectURL(
      new Blob([JSON.stringify(state.result, null, 2)], { type: 'application/json' })
    );
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = `styleai-report-${state.result.id || Date.now()}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
  });

  $('#delete-result').addEventListener('click', async () => {
    const current = state.result;
    const targetId = current?.id || state.activeHistoryId;

    if (targetId) {
      const remaining = loadHistory().filter(
        item => String(item.id) !== String(targetId) && item.result?.id !== targetId
      );
      localStorage.setItem(HISTORY_KEY, JSON.stringify(remaining));
      refreshHistoryBadge();
    }

    if (current?.id && JOB_ID_RE.test(current.id)) {
      try {
        const base = await ensureApiBase();
        await fetch(`${base}/api/jobs/${encodeURIComponent(current.id)}`, { method: 'DELETE' });
      } catch {
        // Ignore network errors during cleanup
      }
    }
    resetToHomeUpload();
  });

  const dialog = $('#history-dialog');
  function renderHistory() {
    const history = loadHistory();
    const listEl = $('#history-list');
    if (!history.length) {
      listEl.innerHTML = '<p class="empty-state">暂无历史诊断记录，上传照片体验一次吧。</p>';
      return;
    }
    listEl.innerHTML = history
      .map(item => {
        const primaryName = item.result?.plans?.[0]?.name || '风格诊断报告';
        const goalTag = item.result?.goal ? ` · ${item.result.goal}` : '';
        return `
          <button class="history-row" data-id="${escapeHtml(item.id)}" type="button">
            <div>
              <b>${escapeHtml(primaryName + goalTag)}</b>
              <span>${escapeHtml(item.date || '')}</span>
            </div>
            <span class="arrow-circle">→</span>
          </button>`;
      })
      .join('');

    listEl.querySelectorAll('.history-row').forEach(row => {
      row.addEventListener('click', () => {
        const found = history.find(entry => String(entry.id) === row.dataset.id);
        if (found) {
          state.result = found.result;
          state.activeHistoryId = found.id;
          state.selectedPlanIndex = 0;
          render();
          dialog.close();
          show('results');
        }
      });
    });
  }

  $('#history-button').addEventListener('click', () => {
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
