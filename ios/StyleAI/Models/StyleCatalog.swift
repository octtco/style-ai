import Foundation

enum StyleCatalog {
    static let strengthLabels: [Int: String] = [
        1: "微调修饰 · 1/5",
        2: "自然升级 · 2/5",
        3: "适度焕新 · 3/5",
        4: "明显突破 · 4/5",
        5: "先锋探索 · 5/5"
    ]

    static let positionLabels: [String: String] = [
        "most_suitable": "最适合你",
        "more_mature": "轻熟进阶",
        "softer_relaxed": "松弛亲和",
        "exploration": "风格探索"
    ]

    static let faceShapeLabels: [String: String] = [
        "oval": "鹅蛋脸",
        "round": "偏圆润脸型",
        "square": "方正下颌",
        "oblong": "修长脸型",
        "heart": "心形轮廓",
        "square_oval": "方圆适中"
    ]

    static let levelLabels: [String: String] = [
        "low": "偏柔和",
        "subtle": "轻柔",
        "soft": "柔和",
        "medium": "均衡适中",
        "medium_high": "适中偏强",
        "high": "立体鲜明",
        "strong": "存在感强"
    ]

    static let hairLengthLabels: [String: String] = [
        "short": "短发",
        "medium": "中短发",
        "long": "中长发"
    ]

    static let limitationLabels: [String: String] = [
        "warm_lighting": "暖色室内光可能轻微影响肤色冷暖判断",
        "no_full_body": "仅半身/面部入镜，穿搭比例按头肩比推算"
    ]

    static let componentLabels: [String: String] = [
        "korean_layered_middle_part": "韩系轻层次中分",
        "soft_curtain": "柔和八字刘海",
        "light_choppy_fringe": "轻薄碎刘海",
        "textured_side_part": "纹理三七侧分",
        "soft_exposed_forehead": "自然露额短发",
        "classic_side_part": "经典二八侧分",
        "long_korean_layers": "韩系中长层次发",
        "relaxed_middle_part": "松弛感自然中分",
        "soft_wavy_layers": "微卷松弛层次发",
        "short_textured_crop": "清爽纹理短碎发",
        "clean_short_layers": "利落层次短发",
        "clean_middle_part": "利落净面中分",
        "controlled_side_part": "克制收拢侧分",
        "minimal_short_cut": "极简干练短发",
        "soft_middle_part": "柔和蓬松中分",
        "light_wavy_fringe": "空气微卷刘海",
        "natural_layers": "自然顺滑层次发",
        "textured_exposed_forehead": "立体露额纹理发",
        "sharp_short_layers": "利落锋感短层次",
        "wet_texture_part": "微湿感线条分界",
        "soft_slick_back": "柔和半背头",
        "clean_exposed_forehead": "干净露额绅士短发",
        "natural_black": "自然黑发",
        "deep_brown": "深棕发色",
        "soft_dark_brown": "柔和暗棕",
        "dark_brown": "低调深褐",
        "cool_black": "冷调黑茶",
        "deep_ash_brown": "深灰棕",
        "soft_black": "雾感柔黑",
        "natural_brown": "自然暖棕",
        "muted_brown": "低饱和雾棕",
        "blue_black": "蓝调冷黑",
        "dark_ash": "暗灰冷棕",
        "thin_gunmetal_soft_square": "枪灰细框方圆镜",
        "clear_gray_frame": "透灰轻感镜框",
        "none": "无镜框（清爽露眉眼）",
        "thin_rectangular_titanium": "极细钛金属矩形镜",
        "gunmetal_frame": "枪灰半正式镜框",
        "browline": "经典眉线框眼镜",
        "thin_silver_round_square": "细银圆方框眼镜",
        "transparent_gray": "透明灰板材框",
        "light_titanium": "轻量原色钛框",
        "simple_thin_frame": "简约细金属镜框",
        "thin_titanium": "极简钛金属细框",
        "frameless": "无框轻量眼镜",
        "minimal_rectangular": "极简窄矩形镜框",
        "transparent_frame": "透明清爽镜框",
        "thin_round_square": "细边微圆方框",
        "light_silver": "浅银细边镜框",
        "dark_rectangular": "深色窄框造型镜",
        "sharp_metal_frame": "棱角金属镜框",
        "fashion_browline": "先锋感眉线镜框",
        "thin_gold_titanium": "细金钛金属镜框",
        "classic_rectangular": "经典窄长方框镜",
        "clean_gray_white": "灰白清爽叠穿",
        "minimal_navy": "极简藏青衬衫领",
        "light_knit": "浅色细针织衫",
        "structured_charcoal": "炭灰挺括外套",
        "clean_navy": "利落深蓝休闲西装",
        "knit_polo": "质感针织 Polo",
        "cream_olive_relaxed": "米白橄榄绿松弛叠穿",
        "cardigan_layers": "宽松开衫层次穿搭",
        "muted_blue_oxford": "低饱和蓝牛津纺衬衫",
        "plain_white_tshirt": "重磅纯白圆领 T 恤",
        "navy_sweatshirt": "藏青简约卫衣",
        "simple_jacket": "干净短款轻夹克",
        "black_white_clean": "黑白极简利落内搭",
        "charcoal_overshirt": "炭灰挺括衬衫式外套",
        "dark_navy_knit": "深藏青高密针织",
        "soft_cream_knit": "奶白柔软圆领针织",
        "cardigan": "温和宽松针织开衫",
        "muted_blue_shirt": "雾霾蓝柔软衬衫",
        "dark_jacket": "暗色立体短夹克",
        "charcoal_layered": "深灰多层次叠穿",
        "deep_blue_street": "深蓝廓形潮流外套",
        "navy_blazer": "经典藏青单西外套",
        "tailored_trousers": "垂感合体西装领型穿搭"
    ]

    static let hairColorHex: [String: String] = [
        "natural_black": "#1F1E1D",
        "deep_brown": "#3B2B23",
        "soft_dark_brown": "#4A382E",
        "dark_brown": "#352720",
        "cool_black": "#1C2026",
        "deep_ash_brown": "#46423E",
        "soft_black": "#2A2927",
        "natural_brown": "#5A4130",
        "muted_brown": "#56493F",
        "blue_black": "#1A2332",
        "dark_ash": "#3A3B3E"
    ]

    static let directionPalettes: [String: [PaletteSwatch]] = [
        "korean_clean": [
            PaletteSwatch(name: "云感奶白", hex: "#F3F1EC"),
            PaletteSwatch(name: "雾感浅灰", hex: "#CFCBC4"),
            PaletteSwatch(name: "静谧藏青", hex: "#2F3E52"),
            PaletteSwatch(name: "冷调枪灰", hex: "#686D73"),
            PaletteSwatch(name: "柔木米褐", hex: "#B9ADA0")
        ],
        "smart_mature": [
            PaletteSwatch(name: "深炭羊毛", hex: "#2E3033"),
            PaletteSwatch(name: "午夜深蓝", hex: "#233142"),
            PaletteSwatch(name: "暖岩灰褐", hex: "#8A8379"),
            PaletteSwatch(name: "象牙白", hex: "#F2EFE9"),
            PaletteSwatch(name: "深棕皮革", hex: "#4B362A")
        ],
        "city_boy": [
            PaletteSwatch(name: "燕麦米白", hex: "#EAE4D7"),
            PaletteSwatch(name: "苔藓橄榄", hex: "#7A8B60"),
            PaletteSwatch(name: "牛津雾蓝", hex: "#6F7F98"),
            PaletteSwatch(name: "原木卡其", hex: "#C2B299"),
            PaletteSwatch(name: "炭灰卫衣", hex: "#4B4D4F")
        ],
        "fresh_casual": [
            PaletteSwatch(name: "纯净棉白", hex: "#F7F6F2"),
            PaletteSwatch(name: "学院藏青", hex: "#2B3B54"),
            PaletteSwatch(name: "鼠尾草绿", hex: "#A7B39F"),
            PaletteSwatch(name: "清爽浅灰", hex: "#D6D4CE"),
            PaletteSwatch(name: "暖沙米色", hex: "#CBBFA9")
        ],
        "minimalist": [
            PaletteSwatch(name: "曜石纯黑", hex: "#1B1B1B"),
            PaletteSwatch(name: "建筑冷灰", hex: "#7E8082"),
            PaletteSwatch(name: "极简骨白", hex: "#F0EEE9"),
            PaletteSwatch(name: "深海暗蓝", hex: "#242D38"),
            PaletteSwatch(name: "冷钛银灰", hex: "#B4B7BA")
        ],
        "soft_gentle": [
            PaletteSwatch(name: "暖杏羊绒", hex: "#EFE6D8"),
            PaletteSwatch(name: "烟粉灰棕", hex: "#C9A7A1"),
            PaletteSwatch(name: "雾霾浅蓝", hex: "#8FA1B3"),
            PaletteSwatch(name: "燕麦驼色", hex: "#C4B199"),
            PaletteSwatch(name: "柔和摩卡", hex: "#6E5D52")
        ],
        "urban_edgy": [
            PaletteSwatch(name: "暗夜机能黑", hex: "#18191B"),
            PaletteSwatch(name: "工业铁灰", hex: "#46494E"),
            PaletteSwatch(name: "赤陶焦棕", hex: "#C9765E"),
            PaletteSwatch(name: "冷钢深蓝", hex: "#2B394A"),
            PaletteSwatch(name: "水泥冷白", hex: "#DCDAD5")
        ],
        "classic_refined": [
            PaletteSwatch(name: "萨维尔藏青", hex: "#1F2D40"),
            PaletteSwatch(name: "法兰绒灰", hex: "#656668"),
            PaletteSwatch(name: "香槟象牙", hex: "#F3EEE3"),
            PaletteSwatch(name: "复古橄榄", hex: "#6B7556"),
            PaletteSwatch(name: "琥珀金棕", hex: "#7D583A")
        ]
    ]

    static func translateComponent(_ key: String?) -> String {
        guard let key, !key.isEmpty else { return "待定" }
        return componentLabels[key] ?? key.replacingOccurrences(of: "_", with: " ")
    }

    static func translatePosition(_ key: String) -> String {
        positionLabels[key] ?? key
    }

    static func translateFaceShape(_ key: String?) -> String {
        guard let key, !key.isEmpty else { return "均衡轮廓" }
        return faceShapeLabels[key] ?? key
    }

    static func translateLevel(_ key: String?) -> String {
        guard let key, !key.isEmpty else { return "适中" }
        return levelLabels[key] ?? key
    }

    static func translateHairLength(_ key: String?) -> String {
        guard let key, !key.isEmpty else { return "中短发" }
        return hairLengthLabels[key] ?? key
    }

    static func translateLimitation(_ key: String) -> String {
        limitationLabels[key] ?? key
    }

    static func palette(for styleId: String) -> [PaletteSwatch] {
        directionPalettes[styleId] ?? directionPalettes["korean_clean"] ?? []
    }

    // MARK: - Built-in Demo Report

    static let demoResult = StyleResult(
        id: "demo-preview",
        status: "completed",
        goal: "让 AI 推荐",
        strength: 3,
        createdAt: nil,
        completedAt: nil,
        isDemo: true,
        imageGenerationEnabled: false,
        profile: StyleProfile(
            face: FaceProfile(shape: "square_oval", jawPresence: "medium", cheekbonePresence: "medium"),
            features: FeatureProfile(
                visualWeight: "medium_high",
                contrast: "high",
                softness: "medium",
                browPresence: "strong",
                eyePresence: "strong"
            ),
            hair: HairProfile(
                density: "high",
                texture: "straight_slight_wave",
                length: "medium",
                currentStyle: "自然蓬松中短发"
            ),
            photoQuality: PhotoQuality(lighting: "柔和自然光", angle: "front", confidence: 0.88),
            limitations: ["当前为内置示例报告，上传你的照片即可生成专属诊断"]
        ),
        plans: [
            StylePlan(
                styleId: "korean_clean",
                name: "韩系 Clean",
                position: "most_suitable",
                score: 0.92,
                components: StyleComponents(
                    hairstyle: "korean_layered_middle_part",
                    hairColor: "natural_black",
                    eyewear: "thin_gunmetal_soft_square",
                    outfit: "clean_gray_white"
                ),
                keywords: ["清爽", "少年感", "精致", "高适配"],
                reason: "你的发量充沛、眉眼重心清晰，轻层次中分既能修饰额角比例，又能放大干净利落的第一眼印象。",
                imageUrl: nil,
                imageNote: nil
            ),
            StylePlan(
                styleId: "smart_mature",
                name: "轻熟利落",
                position: "more_mature",
                score: 0.86,
                components: StyleComponents(
                    hairstyle: "textured_side_part",
                    hairColor: "deep_brown",
                    eyewear: "thin_rectangular_titanium",
                    outfit: "structured_charcoal"
                ),
                keywords: ["成熟", "结构感", "可靠", "通勤质感"],
                reason: "在保留方圆适中轮廓的基础上适度露额，配合挺括肩线与极细钛架，强化沉稳可靠的轻熟气场。",
                imageUrl: nil,
                imageNote: nil
            ),
            StylePlan(
                styleId: "city_boy",
                name: "City Boy",
                position: "softer_relaxed",
                score: 0.81,
                components: StyleComponents(
                    hairstyle: "relaxed_middle_part",
                    hairColor: "soft_dark_brown",
                    eyewear: "transparent_gray",
                    outfit: "cream_olive_relaxed"
                ),
                keywords: ["松弛", "文艺", "自然层次", "低攻击性"],
                reason: "用米白与橄榄绿的低饱和叠穿中和面部高对比度，透明灰板材镜框带来轻松自然的松弛氛围。",
                imageUrl: nil,
                imageNote: nil
            ),
            StylePlan(
                styleId: "urban_edgy",
                name: "都市酷感",
                position: "exploration",
                score: 0.73,
                components: StyleComponents(
                    hairstyle: "textured_exposed_forehead",
                    hairColor: "cool_black",
                    eyewear: "dark_rectangular",
                    outfit: "dark_jacket"
                ),
                keywords: ["先锋", "锋利", "时髦", "风格突破"],
                reason: "顺应高对比度与立体眉眼，加入受控的冷调黑发与窄框造型镜，适合想要明显突破日常印象的场合。",
                imageUrl: nil,
                imageNote: nil
            )
        ]
    )
}
