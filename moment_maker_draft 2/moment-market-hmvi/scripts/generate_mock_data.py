"""Generate 500 realistic hockey ad windows for Moment Market prototype."""
import random
import csv
from pathlib import Path

random.seed(42)

GAMES = [
    {"game_id":"G001","home":"TOR","away":"BOS","rivalry":True,"playoff":False,"elim":False,"national":True,"saturday":False,"demand":"high"},
    {"game_id":"G002","home":"TOR","away":"MTL","rivalry":True,"playoff":False,"elim":False,"national":True,"saturday":True,"demand":"high"},
    {"game_id":"G003","home":"TOR","away":"TBL","rivalry":False,"playoff":True,"elim":False,"national":True,"saturday":False,"demand":"high"},
    {"game_id":"G004","home":"TOR","away":"OTT","rivalry":True,"playoff":False,"elim":False,"national":False,"saturday":False,"demand":"medium"},
    {"game_id":"G005","home":"TOR","away":"NYR","rivalry":False,"playoff":False,"elim":False,"national":True,"saturday":True,"demand":"high"},
    {"game_id":"G006","home":"TOR","away":"EDM","rivalry":False,"playoff":False,"elim":False,"national":True,"saturday":False,"demand":"high"},
    {"game_id":"G007","home":"TOR","away":"FLA","rivalry":False,"playoff":True,"elim":True,"national":True,"saturday":False,"demand":"high"},
    {"game_id":"G008","home":"TOR","away":"VAN","rivalry":False,"playoff":False,"elim":False,"national":True,"saturday":True,"demand":"medium"},
    {"game_id":"G009","home":"TOR","away":"CAR","rivalry":False,"playoff":False,"elim":False,"national":False,"saturday":False,"demand":"medium"},
    {"game_id":"G010","home":"TOR","away":"DET","rivalry":True,"playoff":False,"elim":False,"national":True,"saturday":True,"demand":"high"},
]

ZONES = ["offensive", "neutral", "defensive"]
SIDES = ["left", "right"]
STRENGTHS = ["even", "power_play", "penalty_kill", "five_on_three"]
STRENGTH_WEIGHTS = [0.70, 0.14, 0.12, 0.04]
SCORE_STATES = ["tied", "one_goal", "two_goal", "blowout"]
PRESSURES = ["low", "medium", "high"]
VELOCITIES = ["low", "medium", "high"]
INTENSITIES = ["low", "medium", "high"]
RISKS = ["low", "medium", "high"]
DEMANDS = ["low", "medium", "high"]

def gen_game_windows(game, target_count):
    rows = []
    is_playoff = game["playoff"]
    is_elim = game["elim"]
    is_rivalry = game["rivalry"]
    is_national = game["national"]
    is_saturday = game["saturday"]
    base_demand = game["demand"]

    # Simulate game arc
    periods = ["1", "2", "3"]
    has_ot = random.random() < 0.25
    if has_ot:
        periods.append("OT")

    # Game score arc
    score_diff = 0
    per_window_count = target_count // len(periods)

    for period in periods:
        if period == "OT":
            n_windows = target_count - len(rows)
            minutes_range = range(5, 0, -1)
        else:
            n_windows = per_window_count + random.randint(-3, 3)
            minutes_range = range(20, 0, -1)

        for i in range(max(1, n_windows)):
            if period == "OT":
                mins = random.randint(0, 4)
            else:
                mins = random.randint(0, 19)

            # Score drift
            if random.random() < 0.08:
                score_diff += random.choice([-1, 1])
            score_diff = max(-4, min(4, score_diff))

            if score_diff == 0:
                score_state = "tied"
            elif abs(score_diff) == 1:
                score_state = "one_goal"
            elif abs(score_diff) == 2:
                score_state = "two_goal"
            else:
                score_state = "blowout"

            zone = random.choices(ZONES, weights=[0.35, 0.35, 0.30])[0]
            side = random.choice(SIDES)
            strength = random.choices(STRENGTHS, weights=STRENGTH_WEIGHTS)[0]

            # Late game / empty net logic
            is_late_trailing = period == "3" and mins <= 2 and score_diff < 0
            goalie_pulled = is_late_trailing and random.random() < 0.6
            empty_net = goalie_pulled

            overtime = period == "OT"

            star = random.random() < 0.35
            top_line = random.random() < 0.30
            opp_star = random.random() < 0.25
            milestone = random.random() < 0.06
            hat_trick = random.random() < 0.03
            record_chase = random.random() < 0.02

            pressure = random.choices(PRESSURES, weights=[0.4, 0.35, 0.25])[0]
            shots_for = random.randint(0, 6)
            shots_against = random.randint(0, 5)
            hd_chances = random.randint(0, 3)
            penalties = random.randint(0, 2)
            hits = random.randint(0, 8)
            giveaways = random.randint(0, 3)
            takeaways = random.randint(0, 3)

            # Context-driven values
            crowd = "high" if (is_playoff or is_elim or overtime or (is_rivalry and period == "3")) else random.choices(INTENSITIES, weights=[0.3, 0.45, 0.25])[0]
            social = "high" if (is_national and (overtime or milestone or record_chase)) else random.choices(VELOCITIES, weights=[0.4, 0.4, 0.2])[0]

            visibility = random.randint(20, 98)
            replay_like = random.randint(5, 95)
            if is_national:
                replay_like = min(100, replay_like + 15)
            if overtime:
                replay_like = min(100, replay_like + 20)

            brand_risk = random.choices(RISKS, weights=[0.80, 0.15, 0.05])[0]
            demand = base_demand if random.random() < 0.7 else random.choice(DEMANDS)

            # Outcome probabilities based on context
            base_hve_prob = 0.15
            base_goal_prob = 0.05
            if strength in ("power_play", "five_on_three"):
                base_hve_prob += 0.20
                base_goal_prob += 0.08
            if zone == "offensive":
                base_hve_prob += 0.10
                base_goal_prob += 0.04
            if overtime:
                base_hve_prob += 0.15
                base_goal_prob += 0.10
            if score_state == "tied" and period == "3" and mins <= 5:
                base_hve_prob += 0.10
                base_goal_prob += 0.05
            if star:
                base_hve_prob += 0.05
            if empty_net:
                base_hve_prob += 0.15
                base_goal_prob += 0.12

            # Hidden Danger signals — pressure not captured by simple context
            last_event_type = random.choice(["shot","turnover","hit","faceoff_win","icing","clearance","zone_entry","pass","save"])
            last_event_zone = random.choice(ZONES)
            seconds_since_last_event = random.randint(1, 45)
            event_sequence_speed = random.choice(VELOCITIES)
            recent_xg_for = round(random.uniform(0, 1.6), 2)
            recent_xg_against = round(random.uniform(0, 1.4), 2)
            recent_shot_attempts_for = shots_for + random.randint(0, 5)
            recent_shot_attempts_against = shots_against + random.randint(0, 5)
            recent_slot_touches_for = random.randint(0, 4)
            recent_failed_clears_against = random.randint(0, 3)
            recent_icings_against = random.randint(0, 2)
            defensive_shift_length_avg = round(random.uniform(20, 60), 1)
            attacking_shift_length_avg = round(random.uniform(20, 55), 1)
            fatigue_mismatch = max(0, defensive_shift_length_avg - attacking_shift_length_avg)
            faceoff_taker_win_prob = round(random.uniform(0.35, 0.68), 2)
            opponent_faceoff_taker_win_prob = round(1 - faceoff_taker_win_prob + random.uniform(-0.05, 0.05), 2)
            faceoff_matchup_edge = round(faceoff_taker_win_prob - opponent_faceoff_taker_win_prob, 2)
            strong_side_draw = zone == "offensive" and random.random() < 0.55
            one_timer_side_available = strong_side_draw and random.random() < 0.6
            goalie_recent_shots_faced = random.randint(0, 12)
            goalie_recent_high_danger_shots_faced = random.randint(0, min(6, goalie_recent_shots_faced))
            goalie_recent_rebounds_allowed = random.randint(0, 4)
            goalie_stress_score = min(100, goalie_recent_shots_faced * 5 + goalie_recent_high_danger_shots_faced * 6 + goalie_recent_rebounds_allowed * 10)
            live_moneyline_change = round(random.uniform(-0.08, 0.08), 3)
            live_total_change = round(random.uniform(-0.15, 0.20), 3)
            next_goal_market_prob = round(random.uniform(0.35, 0.65), 2)
            player_prop_signal = round(random.uniform(-0.10, 0.15), 3)
            crowd_noise_level = {"low":30,"medium":60,"high":88}[crowd] + random.randint(-8, 8)
            broadcast_urgency_score = random.randint(20, 90)
            commentary_danger_flag = random.random() < 0.20
            video_emotion_score = random.randint(30, 90)

            # Amplify HVE probability when hidden danger signals cluster
            hidden_boost = 0.0
            if fatigue_mismatch >= 15: hidden_boost += 0.10
            if recent_shot_attempts_against >= 6 and zone != "offensive": hidden_boost += 0.08
            if goalie_stress_score >= 65: hidden_boost += 0.07
            if faceoff_matchup_edge >= 0.15 and zone == "offensive": hidden_boost += 0.06
            if next_goal_market_prob >= 0.60: hidden_boost += 0.05
            if commentary_danger_flag: hidden_boost += 0.04
            base_hve_prob_adj = min(0.85, base_hve_prob + hidden_boost * 0.6)

            # Randomness
            hve = random.random() < base_hve_prob_adj
            goal = random.random() < min(base_goal_prob + hidden_boost * 0.2, 0.50) if hve else random.random() < 0.02

            rows.append({
                "game_id": game["game_id"],
                "home_team": game["home"],
                "away_team": game["away"],
                "team_for_ad": game["home"],
                "home_or_away": "home",
                "period": period,
                "minutes_remaining": mins,
                "score_state": score_state,
                "score_diff": score_diff,
                "faceoff_zone": zone,
                "faceoff_side": side,
                "strength_state": strength,
                "national_broadcast": is_national,
                "saturday_night": is_saturday,
                "rivalry_game": is_rivalry,
                "playoff_game": is_playoff,
                "elimination_game": is_elim,
                "overtime": overtime,
                "empty_net": empty_net,
                "goalie_pulled": goalie_pulled,
                "star_player_on_ice": star,
                "top_line_on_ice": top_line,
                "opponent_star_on_ice": opp_star,
                "milestone_chance": milestone,
                "hat_trick_chance": hat_trick,
                "record_chase": record_chase,
                "recent_pressure": pressure,
                "recent_shots_for": shots_for,
                "recent_shots_against": shots_against,
                "recent_high_danger_chances_for": hd_chances,
                "recent_penalties": penalties,
                "recent_hits": hits,
                "recent_giveaways": giveaways,
                "recent_takeaways": takeaways,
                "crowd_intensity": crowd,
                "social_velocity": social,
                "visibility_score": visibility,
                "replay_likelihood": replay_like,
                "brand_safety_risk": brand_risk,
                "demand_level": demand,
                "high_value_event_next_30_sec": hve,
                "goal_next_30_sec": goal,
                "last_event_type": last_event_type,
                "last_event_zone": last_event_zone,
                "seconds_since_last_event": seconds_since_last_event,
                "event_sequence_speed": event_sequence_speed,
                "recent_xg_for": recent_xg_for,
                "recent_xg_against": recent_xg_against,
                "recent_shot_attempts_for": recent_shot_attempts_for,
                "recent_shot_attempts_against": recent_shot_attempts_against,
                "recent_slot_touches_for": recent_slot_touches_for,
                "recent_failed_clears_against": recent_failed_clears_against,
                "recent_icings_against": recent_icings_against,
                "defensive_shift_length_avg": defensive_shift_length_avg,
                "attacking_shift_length_avg": attacking_shift_length_avg,
                "fatigue_mismatch": fatigue_mismatch,
                "faceoff_taker_win_prob": faceoff_taker_win_prob,
                "opponent_faceoff_taker_win_prob": opponent_faceoff_taker_win_prob,
                "faceoff_matchup_edge": faceoff_matchup_edge,
                "strong_side_draw": strong_side_draw,
                "one_timer_side_available": one_timer_side_available,
                "goalie_recent_shots_faced": goalie_recent_shots_faced,
                "goalie_recent_high_danger_shots_faced": goalie_recent_high_danger_shots_faced,
                "goalie_recent_rebounds_allowed": goalie_recent_rebounds_allowed,
                "goalie_stress_score": goalie_stress_score,
                "live_moneyline_change": live_moneyline_change,
                "live_total_change": live_total_change,
                "next_goal_market_prob": next_goal_market_prob,
                "player_prop_signal": player_prop_signal,
                "crowd_noise_level": crowd_noise_level,
                "broadcast_urgency_score": broadcast_urgency_score,
                "commentary_danger_flag": commentary_danger_flag,
                "video_emotion_score": video_emotion_score,
            })
    return rows


def _inject_elite_windows():
    """Create guaranteed high-HMVI windows for Iconic/Historic tiers."""
    elite = []
    templates = [
        {"game_id":"G007","period":"OT","mins":2,"strength":"power_play","zone":"offensive","playoff":True,"elim":True,"ot":True,
         "star":True,"top_line":True,"opp_star":True,"milestone":True,"record":False,"hat":False,"vis":95,"replay":92},
        {"game_id":"G003","period":"OT","mins":1,"strength":"five_on_three","zone":"offensive","playoff":True,"elim":False,"ot":True,
         "star":True,"top_line":True,"opp_star":True,"milestone":False,"record":True,"hat":False,"vis":96,"replay":95},
        {"game_id":"G007","period":"3","mins":1,"strength":"power_play","zone":"offensive","playoff":True,"elim":True,"ot":False,
         "star":True,"top_line":True,"opp_star":True,"milestone":True,"record":True,"hat":True,"vis":92,"replay":90},
        {"game_id":"G010","period":"OT","mins":3,"strength":"even","zone":"offensive","playoff":False,"elim":False,"ot":True,
         "star":True,"top_line":True,"opp_star":True,"milestone":True,"record":False,"hat":True,"vis":98,"replay":94},
        {"game_id":"G003","period":"3","mins":2,"strength":"power_play","zone":"offensive","playoff":True,"elim":False,"ot":False,
         "star":True,"top_line":True,"opp_star":False,"milestone":True,"record":True,"hat":False,"vis":90,"replay":88},
        {"game_id":"G002","period":"3","mins":1,"strength":"five_on_three","zone":"offensive","playoff":False,"elim":False,"ot":False,
         "star":True,"top_line":True,"opp_star":True,"milestone":False,"record":False,"hat":True,"vis":94,"replay":85},
        {"game_id":"G006","period":"OT","mins":1,"strength":"even","zone":"offensive","playoff":False,"elim":False,"ot":True,
         "star":True,"top_line":True,"opp_star":True,"milestone":True,"record":True,"hat":False,"vis":97,"replay":96},
        {"game_id":"G007","period":"OT","mins":0,"strength":"even","zone":"offensive","playoff":True,"elim":True,"ot":True,
         "star":True,"top_line":True,"opp_star":True,"milestone":True,"record":True,"hat":True,"vis":99,"replay":98},
    ]
    game_map = {g["game_id"]:g for g in GAMES}
    for t in templates:
        g = game_map[t["game_id"]]
        elite.append({
            "game_id":t["game_id"],"home_team":g["home"],"away_team":g["away"],"team_for_ad":g["home"],"home_or_away":"home",
            "period":t["period"],"minutes_remaining":t["mins"],"score_state":"tied","score_diff":0,
            "faceoff_zone":t["zone"],"faceoff_side":"right","strength_state":t["strength"],
            "national_broadcast":True,"saturday_night":g["saturday"],"rivalry_game":g["rivalry"],
            "playoff_game":t["playoff"],"elimination_game":t["elim"],"overtime":t["ot"],
            "empty_net":False,"goalie_pulled":False,"star_player_on_ice":t["star"],
            "top_line_on_ice":t["top_line"],"opponent_star_on_ice":t["opp_star"],
            "milestone_chance":t["milestone"],"hat_trick_chance":t["hat"],"record_chase":t["record"],
            "recent_pressure":"high","recent_shots_for":5,"recent_shots_against":1,
            "recent_high_danger_chances_for":3,"recent_penalties":1,"recent_hits":6,
            "recent_giveaways":0,"recent_takeaways":3,"crowd_intensity":"high","social_velocity":"high",
            "visibility_score":t["vis"],"replay_likelihood":t["replay"],"brand_safety_risk":"low",
            "demand_level":"high","high_value_event_next_30_sec":random.random()<0.8,"goal_next_30_sec":random.random()<0.5,
            "last_event_type":"shot","last_event_zone":t["zone"],"seconds_since_last_event":random.randint(1,10),
            "event_sequence_speed":"high","recent_xg_for":1.2,"recent_xg_against":0.4,
            "recent_shot_attempts_for":7,"recent_shot_attempts_against":2,
            "recent_slot_touches_for":3,"recent_failed_clears_against":2,"recent_icings_against":1,
            "defensive_shift_length_avg":48.0,"attacking_shift_length_avg":32.0,"fatigue_mismatch":16.0,
            "faceoff_taker_win_prob":0.60,"opponent_faceoff_taker_win_prob":0.40,"faceoff_matchup_edge":0.20,
            "strong_side_draw":True,"one_timer_side_available":True,
            "goalie_recent_shots_faced":10,"goalie_recent_high_danger_shots_faced":5,
            "goalie_recent_rebounds_allowed":3,"goalie_stress_score":80,
            "live_moneyline_change":0.05,"live_total_change":0.10,"next_goal_market_prob":0.62,
            "player_prop_signal":0.10,"crowd_noise_level":92,"broadcast_urgency_score":85,
            "commentary_danger_flag":True,"video_emotion_score":88,
        })
    return elite


SPONSORS = [
    {"sponsor_id":"SP001","sponsor_name":"Scotiabank","category":"Banking","annual_budget":2500000,"moment_credit_bank":400000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"National TV,Close Game,High Visibility","excluded_contexts":"Fighting,Controversial","risk_tolerance":"low","visibility_requirement":80,"replay_requirement":70,"brand_safety_requirement":"strict","demand_level":"high","used_credits":125000,"remaining_credits":275000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP002","sponsor_name":"Bell Canada","category":"Telecom","annual_budget":2000000,"moment_credit_bank":350000,"target_tiers":"Premium,Clutch,Iconic,Historic","preferred_contexts":"National TV,Playoff,Rivalry,Star Player","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":60,"replay_requirement":50,"brand_safety_requirement":"standard","demand_level":"high","used_credits":95000,"remaining_credits":255000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP003","sponsor_name":"Toyota Canada","category":"Automotive","annual_budget":1800000,"moment_credit_bank":300000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"National TV,High Visibility,Replay","excluded_contexts":"Fighting","risk_tolerance":"low","visibility_requirement":75,"replay_requirement":65,"brand_safety_requirement":"strict","demand_level":"medium","used_credits":80000,"remaining_credits":220000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP004","sponsor_name":"BetMGM","category":"Sportsbook","annual_budget":1200000,"moment_credit_bank":250000,"target_tiers":"Clutch,Iconic,Historic","preferred_contexts":"OT,Rivalry,Close Game,Power Play,High Volatility","excluded_contexts":"None","risk_tolerance":"high","visibility_requirement":50,"replay_requirement":40,"brand_safety_requirement":"relaxed","demand_level":"high","used_credits":110000,"remaining_credits":140000,"rollover_eligible":False,"make_good_protection":False},
    {"sponsor_id":"SP005","sponsor_name":"FanDuel","category":"Sportsbook","annual_budget":1000000,"moment_credit_bank":200000,"target_tiers":"Clutch,Iconic","preferred_contexts":"OT,Close Game,Elimination,Late Period","excluded_contexts":"None","risk_tolerance":"high","visibility_requirement":45,"replay_requirement":35,"brand_safety_requirement":"relaxed","demand_level":"high","used_credits":85000,"remaining_credits":115000,"rollover_eligible":False,"make_good_protection":False},
    {"sponsor_id":"SP006","sponsor_name":"Tim Hortons","category":"QSR","annual_budget":1500000,"moment_credit_bank":250000,"target_tiers":"Elevated,Premium,Clutch","preferred_contexts":"Broad Reach,Family Friendly,High Visibility","excluded_contexts":"Fighting,Controversial","risk_tolerance":"low","visibility_requirement":65,"replay_requirement":45,"brand_safety_requirement":"strict","demand_level":"medium","used_credits":70000,"remaining_credits":180000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP007","sponsor_name":"Molson Canadian","category":"Beverage","annual_budget":1600000,"moment_credit_bank":300000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"Rivalry,Saturday Night,National TV,Celebration","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":55,"replay_requirement":50,"brand_safety_requirement":"standard","demand_level":"high","used_credits":130000,"remaining_credits":170000,"rollover_eligible":True,"make_good_protection":False},
    {"sponsor_id":"SP008","sponsor_name":"Nike","category":"Apparel","annual_budget":1400000,"moment_credit_bank":275000,"target_tiers":"Iconic,Historic","preferred_contexts":"Star Player,Milestone,Record Chase,Social Velocity,Hat Trick","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":60,"replay_requirement":60,"brand_safety_requirement":"standard","demand_level":"high","used_credits":50000,"remaining_credits":225000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP009","sponsor_name":"Adidas","category":"Apparel","annual_budget":1100000,"moment_credit_bank":200000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"Star Player,Top Line,Milestone,Replay","excluded_contexts":"Fighting","risk_tolerance":"medium","visibility_requirement":65,"replay_requirement":55,"brand_safety_requirement":"standard","demand_level":"medium","used_credits":60000,"remaining_credits":140000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP010","sponsor_name":"TD Bank","category":"Banking","annual_budget":2200000,"moment_credit_bank":375000,"target_tiers":"Premium,Clutch","preferred_contexts":"National TV,High Visibility,Close Game","excluded_contexts":"Fighting,Controversial","risk_tolerance":"low","visibility_requirement":80,"replay_requirement":65,"brand_safety_requirement":"strict","demand_level":"medium","used_credits":100000,"remaining_credits":275000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP011","sponsor_name":"Rogers","category":"Telecom","annual_budget":1900000,"moment_credit_bank":325000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"National TV,Playoff,Saturday Night","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":60,"replay_requirement":50,"brand_safety_requirement":"standard","demand_level":"high","used_credits":90000,"remaining_credits":235000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP012","sponsor_name":"Air Canada","category":"Airline","annual_budget":1300000,"moment_credit_bank":225000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"National TV,Playoff,High Visibility","excluded_contexts":"Controversial","risk_tolerance":"low","visibility_requirement":75,"replay_requirement":60,"brand_safety_requirement":"strict","demand_level":"medium","used_credits":55000,"remaining_credits":170000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP013","sponsor_name":"Samsung","category":"Technology","annual_budget":1000000,"moment_credit_bank":200000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"Replay,Highlight,Star Player,National TV","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":60,"replay_requirement":70,"brand_safety_requirement":"standard","demand_level":"high","used_credits":45000,"remaining_credits":155000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP014","sponsor_name":"Canadian Tire","category":"Retail","annual_budget":900000,"moment_credit_bank":175000,"target_tiers":"Elevated,Premium","preferred_contexts":"Broad Reach,Saturday Night,Family Friendly","excluded_contexts":"Fighting","risk_tolerance":"low","visibility_requirement":60,"replay_requirement":40,"brand_safety_requirement":"strict","demand_level":"medium","used_credits":40000,"remaining_credits":135000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP015","sponsor_name":"Intact Insurance","category":"Insurance","annual_budget":800000,"moment_credit_bank":150000,"target_tiers":"Premium,Clutch","preferred_contexts":"High Visibility,Brand Safe,National TV","excluded_contexts":"Fighting,Controversial,High Volatility","risk_tolerance":"low","visibility_requirement":80,"replay_requirement":60,"brand_safety_requirement":"strict","demand_level":"low","used_credits":35000,"remaining_credits":115000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP016","sponsor_name":"BMW Canada","category":"Automotive","annual_budget":1500000,"moment_credit_bank":275000,"target_tiers":"Clutch,Iconic,Historic","preferred_contexts":"National TV,Playoff,Star Player,High Visibility","excluded_contexts":"None","risk_tolerance":"low","visibility_requirement":80,"replay_requirement":70,"brand_safety_requirement":"strict","demand_level":"high","used_credits":70000,"remaining_credits":205000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP017","sponsor_name":"Uber Eats","category":"QSR","annual_budget":700000,"moment_credit_bank":125000,"target_tiers":"Elevated,Premium","preferred_contexts":"Broad Reach,Social Velocity,Saturday Night","excluded_contexts":"Controversial","risk_tolerance":"medium","visibility_requirement":50,"replay_requirement":40,"brand_safety_requirement":"standard","demand_level":"medium","used_credits":30000,"remaining_credits":95000,"rollover_eligible":False,"make_good_protection":True},
    {"sponsor_id":"SP018","sponsor_name":"Sunlife","category":"Healthcare","annual_budget":750000,"moment_credit_bank":140000,"target_tiers":"Premium,Clutch","preferred_contexts":"High Visibility,Brand Safe,Family Friendly","excluded_contexts":"Fighting,Controversial,High Volatility","risk_tolerance":"low","visibility_requirement":75,"replay_requirement":55,"brand_safety_requirement":"strict","demand_level":"low","used_credits":25000,"remaining_credits":115000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP019","sponsor_name":"Microsoft","category":"Technology","annual_budget":1100000,"moment_credit_bank":200000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"Replay,National TV,Milestone,Record Chase","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":65,"replay_requirement":65,"brand_safety_requirement":"standard","demand_level":"high","used_credits":40000,"remaining_credits":160000,"rollover_eligible":True,"make_good_protection":True},
    {"sponsor_id":"SP020","sponsor_name":"Pepsi","category":"Beverage","annual_budget":1300000,"moment_credit_bank":250000,"target_tiers":"Premium,Clutch,Iconic","preferred_contexts":"Celebration,Star Player,Saturday Night,Rivalry","excluded_contexts":"None","risk_tolerance":"medium","visibility_requirement":55,"replay_requirement":45,"brand_safety_requirement":"standard","demand_level":"high","used_credits":75000,"remaining_credits":175000,"rollover_eligible":True,"make_good_protection":False},
]


def _generate_sponsors():
    out_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "mock_sponsors.csv"
    fieldnames = list(SPONSORS[0].keys())
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(SPONSORS)
    print(f"Generated {len(SPONSORS)} sponsors -> {out_path}")


def main():
    all_rows = []
    target_per_game = 100
    for game in GAMES:
        all_rows.extend(gen_game_windows(game, target_per_game))
    all_rows.extend(_inject_elite_windows())
    all_rows.extend(_inject_elite_windows())

    while len(all_rows) < 1000:
        extra_game = random.choice(GAMES)
        all_rows.extend(gen_game_windows(extra_game, 10))
    random.shuffle(all_rows)
    all_rows = all_rows[:1000]

    out_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "sample_windows.csv"
    fieldnames = list(all_rows[0].keys())
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Generated {len(all_rows)} windows -> {out_path}")

    _generate_sponsors()
    _generate_allocations(all_rows)


def _generate_allocations(windows):
    """Generate 200 sponsor-moment allocations with realistic matching."""
    allocations = []
    alloc_id = 1

    for _ in range(200):
        sp = random.choice(SPONSORS)
        sp_tiers = [t.strip() for t in sp["target_tiers"].split(",")]
        sp_prefs = [p.strip().lower() for p in sp["preferred_contexts"].split(",")]
        sp_excl = [e.strip().lower() for e in sp["excluded_contexts"].split(",") if e.strip().lower() != "none"]

        # Find a matching window (prefer context match)
        candidates = []
        for i, w in enumerate(windows):
            # Build context string
            ctx_parts = []
            if w.get("playoff_game"): ctx_parts.append("playoff")
            if w.get("overtime"): ctx_parts.append("ot")
            if w.get("rivalry_game"): ctx_parts.append("rivalry")
            if w.get("national_broadcast"): ctx_parts.append("national tv")
            if w.get("saturday_night"): ctx_parts.append("saturday night")
            if w.get("star_player_on_ice"): ctx_parts.append("star player")
            if w.get("milestone_chance"): ctx_parts.append("milestone")
            if w.get("score_state") in ("tied","one_goal"): ctx_parts.append("close game")
            if w.get("visibility_score",0) >= 75: ctx_parts.append("high visibility")
            ctx_str = " ".join(ctx_parts)

            has_excl = any(e in ctx_str for e in sp_excl)
            if has_excl:
                continue
            has_pref = sum(1 for p in sp_prefs if p in ctx_str)
            if has_pref > 0:
                candidates.append((i, has_pref, w))

        if not candidates:
            candidates = [(i, 0, w) for i, w in enumerate(windows[:50])]

        candidates.sort(key=lambda x: -x[1])
        idx, _, win = candidates[random.randint(0, min(9, len(candidates)-1))]

        vis = win.get("visibility_score", 50)
        replay_lk = win.get("replay_likelihood", 40)
        ad_sec = round(vis * 0.3, 1)
        impressions = int(vis * 3000)
        fit_score = random.randint(55, 95)

        # Delivery status
        vis_req = sp["visibility_requirement"]
        rep_req = sp["replay_requirement"]
        if vis < vis_req - 20 or replay_lk < rep_req - 20:
            delivery = "Weak"
            make_good = sp["make_good_protection"]
        elif vis < vis_req or replay_lk < rep_req:
            delivery = "Partial"
            make_good = random.random() < 0.3 and sp["make_good_protection"]
        else:
            delivery = "Full"
            make_good = False

        # Rollover
        if delivery == "Weak" and sp["rollover_eligible"]:
            rollover = "Triggered"
        elif delivery == "Partial" and sp["rollover_eligible"] and random.random() < 0.2:
            rollover = "Partial"
        else:
            rollover = "None"

        credit = random.randint(8000, 60000)

        allocations.append({
            "allocation_id": f"A{alloc_id:04d}",
            "sponsor_id": sp["sponsor_id"],
            "moment_id": f"M{idx+1:04d}",
            "credit_used": credit,
            "delivery_status": delivery,
            "make_good_required": make_good,
            "rollover_status": rollover,
            "sponsor_fit_score": fit_score,
            "replay_visible": "Yes" if replay_lk >= 60 else "No",
            "ad_visible_seconds": ad_sec,
            "estimated_impressions": impressions,
        })
        alloc_id += 1

    out_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "mock_sponsor_allocations.csv"
    fieldnames = list(allocations[0].keys())
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(allocations)
    print(f"Generated {len(allocations)} allocations -> {out_path}")


if __name__ == "__main__":
    main()
