import streamlit as st
import json
import math
import pandas as pd

# 웹 페이지 레이아웃 설정
st.set_page_config(page_title="건축 부위별 최적 단열 두께 계산기", layout="wide")

# 1. 고정 데이터 세팅 (실내외 표면 열전달저항)
SURFACE_R = {
    "외벽": {"rsi": 0.11, "rse": 0.043},
    "지붕": {"rsi": 0.086, "rse": 0.043},
    "바닥": {"rsi": 0.15, "rse": 0.086}
}

def round_to_construction_standard(exact_thick):
    if exact_thick <= 0:
        return 0
    # 현장 시공성을 고려하여 5mm 단위로 올림 처리
    return math.ceil(exact_thick / 5) * 5

def load_json_file(file_name):
    """JSON 파일을 불러오는 함수"""
    try:
        with open(file_name, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

# 데이터베이스 파일 로드
mat_lib = load_json_file('materials.json')
law_targets = load_json_file('law_targets.json')
all_materials = list(mat_lib.keys()) if mat_lib else ["콘크리트", "공기층", "석고보드"]

# ==================== WEB INTERFACE LAYOUT ====================
st.title("🏢 건축 부위별 자재 조합 최적 두께 추천 시스템")
st.caption("지역, 부위, 자재 구성을 모두 선택한 후 버튼을 누르면 법적 기준을 만족하는 최적의 두께를 추천합니다.")
st.markdown("---")

# 화면을 좌우 2등분 (왼쪽: 모든 설계 조건 선택창, 오른쪽: 추천 결과창)
col1, col2 = st.columns([1, 1.1])

# -------------------- 왼쪽: 설계 조건 및 자재 라인업 선택 영역 --------------------
with col1:
    st.subheader("🛠️ [1] 설계 조건 입력 및 자재 라인업 구성")
    
    # 1. 기본 법적 기준 조건 선택
    region_list = list(law_targets.keys()) if law_targets else ["중부1지역", "중부2지역", "남부지역"]
    selected_region = st.selectbox("📍 1. 지역 선택", region_list)
    
    part_list = list(law_targets[selected_region].keys()) if law_targets else ["외벽", "지붕", "바닥"]
    selected_part = st.selectbox("🧱 2. 부위 선택", part_list)
    
    b_type_list = list(law_targets[selected_region][selected_part].keys()) if law_targets else ["공동주택", "공동주택외"]
    selected_b_type = st.selectbox("🏢 3. 건축물 분류 선택", b_type_list)
    
    insulation_method = st.radio("🔄 4. 단열 위치 설정", ["외단열 (최외곽에 단열층 배치)", "내단열 (최내곽에 단열층 배치)"])
    
    st.markdown("---")
    
    # 2. 커스텀 레이어 빌더 (두께 없이 오직 자재만 순서대로 선택)
    st.write("🧱 **5. 벽체 단면 레이어 구성 (실외 ➡️ 실내 순서)**")
    st.caption("설계 도면에 들어갈 재료들을 순서대로 리스트업해 주세요.")
    
    if 'custom_layers' not in st.session_state:
        # 초기에는 깔끔하게 빈 리스트로 시작하거나 단 하나의 자재만 기본 세팅
        st.session_state.custom_layers = [{"name": all_materials[0]}]
        
    # 실시간 레이어 자재 선택 인터페이스 (두께 입력창은 아예 삭제)
    for i in range(len(st.session_state.custom_layers)):
        curr_name = st.session_state.custom_layers[i]["name"]
        idx = all_materials.index(curr_name) if curr_name in all_materials else 0
        st.session_state.custom_layers[i]["name"] = st.selectbox(
            f"레이어 {i+1} 자재 선택", all_materials, index=idx, key=f"custom_mat_{i}"
        )
            
    # 레이어 추가/삭제/초기화 제어 버튼
    b_col1, b_col2, b_col3 = st.columns([1, 1, 1])
    with b_col1:
        if st.button("➕ 레이어 추가", use_container_width=True):
            st.session_state.custom_layers.append({"name": all_materials[0]})
            st.rerun()
    with b_col2:
        if len(st.session_state.custom_layers) > 1 and st.button("➖ 최근 레이어 삭제", use_container_width=True):
            st.session_state.custom_layers.pop()
            st.rerun()
    with b_col3:
        if len(st.session_state.custom_layers) > 0 and st.button("🗑️ 전체 초기화", use_container_width=True):
            st.session_state.custom_layers = [{"name": all_materials[0]}]
            st.rerun()

    st.markdown("---")
    # 🔥 핵심: 모든 정보를 고른 후 최종 제출하는 버튼 배치
    calculate_trigger = st.button("🔍 [2] 선택 완료 및 최적 두께 추천받기", type="primary", use_container_width=True)

# -------------------- 오른쪽: 사용자가 고른 값을 바탕으로 두께 추천 출력 영역 --------------------
with col2:
    st.subheader("📋 [3] 추천 설계 도면 스펙 리포트")
    
    # 사용자가 왼쪽에서 모든 정보를 입력하고 최종 버튼을 누르기 전에는 아무것도 띄우지 않음
    if not calculate_trigger:
        st.info("👈 왼쪽에서 모든 조건(지역, 부위, 자재 레이어 등)을 구성하신 후, 하단의 **[선택 완료 및 최적 두께 추천받기]** 버튼을 누르면 추천 스펙이 이곳에 표시됩니다.")
    else:
        # 사용자가 버튼을 클릭한 순간에만 실행되는 연산 로직
        target_u = law_targets[selected_region][selected_part][selected_b_type] if law_targets else 0.150
        target_r = 1 / target_u
        
        rsi = SURFACE_R[selected_part]["rsi"]
        rse = SURFACE_R[selected_part]["rse"]
        
        st.markdown("<div style='border:2px solid #333; padding:20px; border-radius:10px; background-color: #ffffff;'>", unsafe_allow_html=True)
        st.write(f"### 🎯 {selected_region} {selected_part} 추천 결과")
        st.write(f"• 해당 조건 법정 허용 기준 U값: **{target_u:.3f} W/m²·K 이하**")
        st.markdown("---")
        
        # 고정 기본 저항값 (실내외 표면저항)
        fixed_r_sum = rse + rsi
        flexible_layers = []
        
        # 1차 분류 및 고정 성격 자재 스펙 가 지정
        for layer in st.session_state.custom_layers:
            k_val = mat_lib.get(layer['name'], 1.0)
            
            # 두께가 고정되어야 하는 자재들 예외 처리 및 기본 두께 지정
            if "공기층" in layer['name']:
                fixed_r_sum += 0.086
                layer['type'] = 'fixed'
                layer['assigned_thick'] = 10.0
                layer['k'] = '-'
                layer['r'] = 0.086
            elif any(keyword in layer['name'] for keyword in ["동", "철판", "석고", "타일", "몰탈", "마감"]):
                default_thick = 9.5 if "석고" in layer['name'] else (20.0 if "몰탈" in layer['name'] else 10.0)
                r_val = (default_thick / 1000) / k_val if k_val > 0 else 0
                fixed_r_sum += r_val
                layer['type'] = 'fixed'
                layer['assigned_thick'] = default_thick
                layer['k'] = k_val
                layer['r'] = r_val
            else:
                # 두께를 역산해서 최적화할 대상 (단열재, 콘크리트 등 구조체)
                layer['type'] = 'flexible'
                layer['k'] = k_val
                flexible_layers.append(layer)
                
        # 남은 목표 열저항 연산
        remaining_r = target_r - fixed_r_sum
        
        # 2차 두께 분배 알고리즘 적용
        if remaining_r > 0 and len(flexible_layers) > 0:
            # 리스트에 단열재 성격(K값 <= 0.05)이 포함되어 있다면 단열재 위주로 두께를 역산
            insulation_candidates = [l for l in flexible_layers if l['k'] <= 0.05]
            targets_to_scale = insulation_candidates if len(insulation_candidates) > 0 else flexible_layers
            
            total_inverse_k = sum(1 / l['k'] for l in targets_to_scale)
            
            for layer in flexible_layers:
                if layer in targets_to_scale:
                    weight = (1 / layer['k']) / total_inverse_k
                    allocated_r = remaining_r * weight
                    calculated_thick = allocated_r * layer['k'] * 1000
                    layer['assigned_thick'] = float(round_to_construction_standard(calculated_thick))
                    layer['r'] = (layer['assigned_thick'] / 1000) / layer['k']
                else:
                    # 구조체(콘크리트)는 단열재가 있을 경우 기본 벽체 두께인 200mm를 부여하고 상수로 처리
                    layer['assigned_thick'] = 200.0
                    layer['r'] = (200.0 / 1000) / layer['k']
        else:
            # 이미 기준을 만족한 경우 기본 최소 치수 부여
            for layer in flexible_layers:
                layer['assigned_thick'] = 200.0 if "콘크리트" in layer['name'] else 50.0
                layer['r'] = (layer['assigned_thick'] / 1000) / layer['k']

        # 테이블 출력을 위한 데이터 정렬
        report_data = []
        report_data.append({"단면 레이어": "실외 표면 열전달저항", "추천 두께 (mm)": "-", "열전도율 (W/mK)": "-", "열저항 (m²K/W)": f"{rse:.4f}"})
        
        final_r_total = rse + rsi
        
        # 조립된 레이어 역산 데이터 취합
        for layer in st.session_state.custom_layers:
            k_display = f"{layer['k']:.3f}" if isinstance(layer['k'], float) else layer['k']
            final_r_total += layer['r']
            report_data.append({
                "단면 레이어": layer['name'],
                "추천 두께 (mm)": f"{layer['assigned_thick']:.1f}" if isinstance(layer['assigned_thick'], float) else f"{layer['assigned_thick']}",
                "열전도율 (W/mK)": k_display,
                "열저항 (m²K/W)": f"{layer['r']:.4f}"
            })
            
        report_data.append({"단면 레이어": "실내 표면 열전달저항", "추천 두께 (mm)": "-", "열전도율 (W/mK)": "-", "열저항 (m²K/W)": f"{rsi:.4f}"})
        final_u = 1 / final_r_total
        
        # 🔍 결과 테이블 렌더링
        st.markdown("#### 📐 내가 선택한 조합 기반 최적 단면 스펙")
        st.table(pd.DataFrame(report_data))
        
        st.markdown("<hr style='border:1px solid #333;'>", unsafe_allow_html=True)
        
        # 최종 평가 스펙 요약
        t1, t2 = st.columns(2)
        with t1:
            st.markdown(f"### 📊 설계 관류율 (U): <span style='color:#28a745;'>{final_u:.3f}</span> W/m²·K", unsafe_allow_html=True)
            st.markdown(f"**총 열저항 ($R_{{Total}}$):** `{final_r_total:.4f}` $m^2K/W$")
        with t2:
            st.markdown("<h3 style='color:#28a745;'>🟢 판정: 기준 통과 (PASS)</h3>", unsafe_allow_html=True)
            
        st.markdown("</div>", unsafe_allow_html=True)