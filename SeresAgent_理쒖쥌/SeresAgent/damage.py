# ============================================================
# damage.py : SERES ONLINE 데미지 계산기
#   출처: SERES ONLINE 시스템 가이드 '데미지 계산 공식 / 스탯 시스템' (2026.11.18 기준)
#   올스탯 패치 반영: 올스탯 %는 직접 투자한 스탯에만 적용됩니다.
#
#   계산 순서
#   ① 유효 공격력 = (기본 공격력 + 추가 공격력) × 무기 주스탯 배율 × (1 + 피해%)
#   ② × 레벨 차이 보정   ③ × 방어 감쇠   ④ × 보스 피해%·최종 피해%
#   ⑤ × 비전 초월(마법 무기만)   ⑥ 랜덤 0.7~1.3배, 치명타면 × 치명 배수
# ============================================================

WEAPONS = ["근접", "단검", "활", "라이플", "마법"]


def level_bonus(my_level, mob_level, is_boss):
    # 내 레벨 - 몬스터 레벨 차이에 따른 데미지 배율 (가이드 표)
    diff = my_level - mob_level
    if diff >= 10:
        bonus = 1.50
    elif diff >= 6:
        bonus = 1.40
    elif diff >= 4:
        bonus = 1.30
    elif diff >= 2:
        bonus = 1.20
    elif diff == 1:
        bonus = 1.10
    elif diff >= -5:
        bonus = 1.00
    elif diff == -6:
        bonus = 0.90
    elif diff == -7:
        bonus = 0.80
    elif diff == -8:
        bonus = 0.70
    elif diff == -9:
        bonus = 0.60
    elif diff >= -19:
        bonus = 0.50
    else:
        bonus = 0.01
    # 보스는 내 레벨이 더 높아도 추가 데미지가 없음
    if is_boss and bonus > 1.0:
        bonus = 1.0
    return bonus


def defense_rate(flat_def, percent_def, pen_flat, pen_percent):
    # 몬스터 방어력 때문에 데미지가 얼마나 남는지 (1.0 = 그대로, 0.5 = 절반)
    # % 관통은 먼저 % 방어를 상쇄하고, 남으면 고정 방어를 비율로 줄인다 (순서는 추정)
    if pen_percent > 0:
        used = min(percent_def, pen_percent)
        percent_def = percent_def - used
        flat_def = flat_def * (1 - (pen_percent - used) / 100)
    # 고정 관통은 고정 방어를 빼고, 남으면 % 방어를 조금 더 깎는다
    flat_def = flat_def - pen_flat
    if flat_def < 0:
        left = -flat_def
        flat_def = 0
        percent_def = max(0, percent_def - left / (left + 150) * 100)
    # 고정 방어는 곡선(방어 150이면 절반), % 방어는 그대로 빼기
    return (1 - flat_def / (flat_def + 150)) * (1 - percent_def / 100)


def calculate_damage(me, mob):
    # me : 내 캐릭터 정보 딕셔너리, mob : 몬스터 정보 딕셔너리
    weapon = me["weapon"]

    # 1) 총 스탯 계산
    #    투자 스탯   × (1 + 스탯% + 올스탯%)
    #    장비 스탯   × (1 + 스탯%)
    #    코어·음식·비약 스탯은 % 적용 없이 그대로 더함
    total = {}
    for stat in ["str", "dex", "int"]:
        total[stat] = (me["invested"][stat] * (1 + me["stat_percent"] / 100 + me["all_stat_percent"] / 100)
                       + me["gear"][stat] * (1 + me["stat_percent"] / 100)
                       + me["core"][stat])

    # 2) 기본 공격력 (투자 스탯으로만 계산)
    if weapon == "마법":
        base_attack = 1 + me["invested"]["int"]
    else:
        base_attack = 1 + me["invested"]["str"] + me["invested"]["dex"] * 0.5

    # 3) 무기별 주스탯 배율
    if weapon == "근접":
        weapon_rate = 1 + total["str"] * 0.002
    elif weapon == "단검":
        weapon_rate = 1 + (total["str"] + total["dex"]) * 0.002
    elif weapon == "활":
        weapon_rate = 1 + total["dex"] * 0.0025
    elif weapon == "라이플":
        weapon_rate = 1 + total["dex"] * 0.0015
    else:  # 마법
        weapon_rate = 1 + total["int"] * 0.002

    # ① 유효 공격력
    attack = (base_attack + me["attack_bonus"]) * weapon_rate * (1 + me["damage_percent"] / 100)

    # ② 레벨 차이, ③ 방어 감쇠
    level_rate = level_bonus(me["level"], mob["level"], mob["boss"])
    def_rate = defense_rate(mob["flat_def"], mob["percent_def"], me["pen_flat"], me["pen_percent"])

    # ④ 보스 피해 (보스일 때만), 최종 피해
    boss_rate = 1 + me["boss_percent"] / 100 if mob["boss"] else 1.0
    final_rate = 1 + me["final_percent"] / 100

    # ⑤ 비전 초월 : 마법 무기, 총 INT가 1000을 넘는 만큼 1당 0.05%
    if weapon == "마법" and total["int"] > 1000:
        arcane_rate = 1 + (total["int"] - 1000) * 0.0005
    else:
        arcane_rate = 1.0

    average = attack * level_rate * def_rate * boss_rate * final_rate * arcane_rate

    # ⑥ 치명타 : 확률 = DEX × 0.1% (최대 50%) + 추가 확률, 최대 100%
    crit_chance = min(50, total["dex"] * 0.1) + me["crit_chance"]
    crit_chance = min(100, crit_chance)
    #    치명 피해 = 기본 150% + STR × 0.15% + (DEX - 500) × 0.15% + 추가 치명 피해
    crit_damage = 150 + total["str"] * 0.15 + max(0, total["dex"] - 500) * 0.15 + me["crit_damage"]
    crit_rate = crit_damage / 100

    # 치명타 확률까지 반영한 '기대 평균' 데미지
    expected = average * (1 - crit_chance / 100) + average * crit_rate * (crit_chance / 100)

    return {
        "일반 최소": average * 0.7, "일반 평균": average, "일반 최대": average * 1.3,
        "치명 최소": average * 0.7 * crit_rate, "치명 평균": average * crit_rate, "치명 최대": average * 1.3 * crit_rate,
        "기대 평균": expected,
        "치명타 확률(%)": crit_chance, "치명 배수": crit_rate,
        "총 STR": total["str"], "총 DEX": total["dex"], "총 INT": total["int"],
        "기본 공격력": base_attack, "무기 배율": weapon_rate, "유효 공격력": attack,
        "레벨 보정": level_rate, "방어 감쇠": def_rate, "비전 초월": arcane_rate,
    }


# 예시 입력값 (사이트의 기본값으로 사용) - 모의 값
EXAMPLE_ME = {
    "weapon": "근접", "level": 100,
    "invested": {"str": 300, "dex": 100, "int": 0},
    "gear": {"str": 0, "dex": 0, "int": 0},
    "core": {"str": 0, "dex": 0, "int": 0},
    "stat_percent": 0, "all_stat_percent": 0,
    "attack_bonus": 200, "damage_percent": 50,
    "boss_percent": 0, "final_percent": 0,
    "crit_chance": 0, "crit_damage": 0,
    "pen_flat": 0, "pen_percent": 0,
}
EXAMPLE_MOB = {"level": 100, "boss": False, "flat_def": 150, "percent_def": 30}
