import os
import shutil
import pandas as pd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

import plotly.graph_objects as go

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STEPS_CSV = os.path.join(BASE_DIR, "steps.csv")
TRACKS_CSV = os.path.join(BASE_DIR, "tracks.csv")

RESULTS_DIR = os.path.join(BASE_DIR, "results")

CUBE_HALF_SIZE_UM = 50.0
EV_TO_MEV = 1e-6


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def create_unique_experiment_dir(base_dir):
    ensure_dir(base_dir)
    counter = 1
    while True:
        exp_dir = os.path.join(base_dir, f"experiment_{counter}")
        if not os.path.exists(exp_dir):
            os.makedirs(exp_dir)
            return exp_dir
        counter += 1


def inside_cube(df, x_col, y_col, z_col, half_size=CUBE_HALF_SIZE_UM):
    return df[
        (df[x_col].abs() <= half_size) &
        (df[y_col].abs() <= half_size) &
        (df[z_col].abs() <= half_size)
    ].copy()


def add_radius(df, x_col, y_col, out_col="r_um"):
    df = df.copy()
    df[out_col] = (df[x_col] ** 2 + df[y_col] ** 2) ** 0.5
    return df


def save_csv_table(df, filepath):
    df.to_csv(filepath, index=False, encoding="utf-8-sig")


def save_excel_tables(excel_path, tables_dict):
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        for sheet_name, df in tables_dict.items():
            safe_sheet_name = sheet_name[:31]
            df.to_excel(writer, sheet_name=safe_sheet_name, index=False)


def compute_track_lengths(steps):
    lengths = (
        steps.groupby(["event_id", "track_id"], as_index=False)["step_length_um"]
        .sum()
        .rename(columns={"step_length_um": "track_length_um"})
    )
    return lengths


def mark_end_inside_cube(tracks, half_size=CUBE_HALF_SIZE_UM):
    tracks = tracks.copy()
    tracks["end_inside_cube"] = (
        (tracks["x1_um"].abs() <= half_size) &
        (tracks["y1_um"].abs() <= half_size) &
        (tracks["z1_um"].abs() <= half_size)
    )
    return tracks


def proton_steps_all(steps):
    proton = steps[
        (steps["particle"] == "proton") &
        (steps["parent_id"] == 0)
    ].copy()
    proton = proton.sort_values(["event_id", "track_id", "step_no"])
    return proton


def proton_steps_inside_cube(steps):
    proton = proton_steps_all(steps)
    proton = inside_cube(proton, "x_um", "y_um", "z_um")
    proton = proton.sort_values(["event_id", "track_id", "step_no"])
    return proton


def proton_summary(steps, half_size=CUBE_HALF_SIZE_UM):
    proton_all = proton_steps_all(steps)
    if proton_all.empty:
        return None

    proton_in = proton_all[
        (proton_all["x_um"].abs() <= half_size) &
        (proton_all["y_um"].abs() <= half_size) &
        (proton_all["z_um"].abs() <= half_size)
    ].copy()

    if proton_in.empty:
        return None

    initial_ekin_mev = float(proton_in.iloc[0]["ekin_eV"]) * EV_TO_MEV
    final_ekin_inside_mev = float(proton_in.iloc[-1]["ekin_eV"]) * EV_TO_MEV
    track_length_inside = float(proton_in["step_length_um"].sum())
    proton_exited_cube = len(proton_all) > len(proton_in)

    return {
        "initial_ekin_MeV": initial_ekin_mev,
        "final_ekin_inside_cube_MeV": final_ekin_inside_mev,
        "track_length_inside_cube_um": track_length_inside,
        "proton_exited_cube": bool(proton_exited_cube),
        "n_steps_inside_cube": int(len(proton_in)),
    }


def secondary_electron_tracks(tracks):
    return tracks[
        (tracks["particle"] == "e-") &
        (tracks["parent_id"] > 0)
    ].copy()


def electron_birth_points_in_cube(tracks):
    electrons = secondary_electron_tracks(tracks)
    electrons = inside_cube(electrons, "x0_um", "y0_um", "z0_um")
    birth_points = electrons[[
        "event_id", "track_id", "parent_id", "particle", "creator_process",
        "x0_um", "y0_um", "z0_um", "ekin0_eV", "track_length_um", "end_inside_cube"
    ]].copy()
    birth_points["ekin0_MeV"] = birth_points["ekin0_eV"] * EV_TO_MEV
    return birth_points


def electron_end_points_in_cube(tracks):
    electrons = secondary_electron_tracks(tracks)
    electrons = inside_cube(electrons, "x1_um", "y1_um", "z1_um")
    end_points = electrons[[
        "event_id", "track_id", "parent_id", "particle", "creator_process",
        "x1_um", "y1_um", "z1_um", "ekin1_eV", "n_steps", "track_length_um", "end_inside_cube"
    ]].copy()
    end_points["ekin1_MeV"] = end_points["ekin1_eV"] * EV_TO_MEV
    return end_points


def electron_tracks_for_tables(tracks):
    electrons = secondary_electron_tracks(tracks).copy()
    cols = [
        "event_id", "track_id", "parent_id", "particle", "creator_process",
        "x0_um", "y0_um", "z0_um",
        "x1_um", "y1_um", "z1_um",
        "ekin0_eV", "ekin1_eV", "n_steps", "track_length_um", "end_inside_cube"
    ]
    electrons = electrons[cols].copy()
    electrons["ekin0_MeV"] = electrons["ekin0_eV"] * EV_TO_MEV
    electrons["ekin1_MeV"] = electrons["ekin1_eV"] * EV_TO_MEV
    return electrons


def plot_primary_proton_xz(steps, plots_dir):
    proton = proton_steps_inside_cube(steps)
    if proton.empty:
        print("Нет точек главного трека протона внутри куба.")
        return proton

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(proton["z_um"], proton["x_um"], marker="o", markersize=2, linewidth=1)
    ax.set_xlabel("z, um")
    ax.set_ylabel("x, um")
    ax.set_title("Главный трек proton: x(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "primary_proton_xz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return proton


def plot_primary_proton_rz(steps, plots_dir):
    proton = proton_steps_inside_cube(steps)
    proton = add_radius(proton, "x_um", "y_um", "r_um")
    if proton.empty:
        print("Нет точек главного трека протона внутри куба.")
        return proton

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(proton["z_um"], proton["r_um"], marker="o", markersize=2, linewidth=1)
    ax.set_xlabel("z, um")
    ax.set_ylabel("r, um")
    ax.set_title("Главный трек proton: r(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "primary_proton_rz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return proton


def plot_primary_proton_3d_png(steps, plots_dir):
    proton = proton_steps_inside_cube(steps)
    if proton.empty:
        return proton

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot(proton["x_um"], proton["y_um"], proton["z_um"], linewidth=1)
    ax.set_xlabel("x, um")
    ax.set_ylabel("y, um")
    ax.set_zlabel("z, um")
    ax.set_title("Главный трек proton в 3D")
    plt.savefig(os.path.join(plots_dir, "primary_proton_3d.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return proton


def plot_primary_proton_3d_html(steps, plots_dir):


    proton = proton_steps_inside_cube(steps)
    if proton.empty:
        return

    fig = go.Figure(
        data=[
            go.Scatter3d(
                x=proton["x_um"],
                y=proton["y_um"],
                z=proton["z_um"],
                mode="lines+markers",
                marker=dict(size=2),
                line=dict(width=4),
                name="proton"
            )
        ]
    )

    fig.update_layout(
        title="Главный трек proton в 3D",
        scene=dict(
            xaxis_title="x, um",
            yaxis_title="y, um",
            zaxis_title="z, um"
        )
    )

    fig.write_html(os.path.join(plots_dir, "primary_proton_3d.html"))


def plot_proton_energy_vs_z(steps, plots_dir):
    proton = proton_steps_inside_cube(steps)
    if proton.empty:
        return proton

    proton = proton.copy()
    proton["ekin_MeV"] = proton["ekin_eV"] * EV_TO_MEV

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(proton["z_um"], proton["ekin_MeV"], linewidth=1)
    ax.set_xlabel("z, um")
    ax.set_ylabel("KinE, MeV")
    ax.set_title("Энергия протона внутри куба: KinE(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "proton_energy_vs_z.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return proton


def plot_proton_energy_vs_track_length(steps, plots_dir):
    proton = proton_steps_inside_cube(steps)
    if proton.empty:
        return proton

    proton = proton.copy()
    proton["ekin_MeV"] = proton["ekin_eV"] * EV_TO_MEV
    proton["s_um"] = proton["step_length_um"].cumsum()

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(proton["s_um"], proton["ekin_MeV"], linewidth=1)
    ax.set_xlabel("Накопленная длина трека, um")
    ax.set_ylabel("KinE, MeV")
    ax.set_title("Энергия протона внутри куба: KinE(s)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "proton_energy_vs_track_length.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return proton


def plot_electron_birth_points_xz(tracks, plots_dir):
    birth_points = electron_birth_points_in_cube(tracks)
    if birth_points.empty:
        print("Нет точек рождения вторичных электронов внутри куба.")
        return birth_points

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(birth_points["z0_um"], birth_points["x0_um"], s=8, alpha=0.6)
    ax.set_xlabel("z, um")
    ax.set_ylabel("x, um")
    ax.set_title("Точки рождения вторичных электронов: x(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_birth_xz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return birth_points


def plot_electron_birth_points_yz(tracks, plots_dir):
    birth_points = electron_birth_points_in_cube(tracks)
    if birth_points.empty:
        return birth_points

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(birth_points["z0_um"], birth_points["y0_um"], s=8, alpha=0.6)
    ax.set_xlabel("z, um")
    ax.set_ylabel("y, um")
    ax.set_title("Точки рождения вторичных электронов: y(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_birth_yz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return birth_points


def plot_electron_end_points_xz(tracks, plots_dir):
    end_points = electron_end_points_in_cube(tracks)
    if end_points.empty:
        print("Нет конечных точек вторичных электронов внутри куба.")
        return end_points

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(end_points["z1_um"], end_points["x1_um"], s=8, alpha=0.6)
    ax.set_xlabel("z, um")
    ax.set_ylabel("x, um")
    ax.set_title("Конечные точки вторичных электронов: x(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_endpoints_xz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return end_points


def plot_electron_end_points_yz(tracks, plots_dir):
    end_points = electron_end_points_in_cube(tracks)
    if end_points.empty:
        return end_points

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(end_points["z1_um"], end_points["y1_um"], s=8, alpha=0.6)
    ax.set_xlabel("z, um")
    ax.set_ylabel("y, um")
    ax.set_title("Конечные точки вторичных электронов: y(z)")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_endpoints_yz.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return end_points


def plot_electron_endpoints_3d_png(tracks, plots_dir):
    end_points = electron_end_points_in_cube(tracks)
    if end_points.empty:
        return end_points

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(
        end_points["x1_um"],
        end_points["y1_um"],
        end_points["z1_um"],
        s=5,
        alpha=0.5
    )
    ax.set_xlabel("x, um")
    ax.set_ylabel("y, um")
    ax.set_zlabel("z, um")
    ax.set_title("Конечные точки вторичных электронов в 3D")
    plt.savefig(os.path.join(plots_dir, "electron_endpoints_3d.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return end_points


def plot_electron_endpoints_3d_html(tracks, plots_dir):

    end_points = electron_end_points_in_cube(tracks)
    if end_points.empty:
        return

    fig = go.Figure(
        data=[
            go.Scatter3d(
                x=end_points["x1_um"],
                y=end_points["y1_um"],
                z=end_points["z1_um"],
                mode="markers",
                marker=dict(size=2),
                name="electron endpoints"
            )
        ]
    )

    fig.update_layout(
        title="Конечные точки вторичных электронов в 3D",
        scene=dict(
            xaxis_title="x, um",
            yaxis_title="y, um",
            zaxis_title="z, um"
        )
    )

    fig.write_html(os.path.join(plots_dir, "electron_endpoints_3d.html"))


def plot_electron_final_energy_hist(tracks, plots_dir):
    electrons = electron_tracks_for_tables(tracks)
    electrons_in_cube_end = electrons[electrons["end_inside_cube"]].copy()
    if electrons_in_cube_end.empty:
        print("Нет вторичных электронов для гистограммы конечной энергии.")
        return electrons_in_cube_end

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(electrons_in_cube_end["ekin1_MeV"], bins=60)
    ax.set_xlabel("Конечная энергия, MeV")
    ax.set_ylabel("Число электронов")
    ax.set_title("Распределение конечной энергии вторичных электронов")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_final_energy_hist.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return electrons_in_cube_end


def plot_electron_track_length_hist(tracks, plots_dir):
    electrons = electron_tracks_for_tables(tracks)
    if electrons.empty:
        return electrons

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(electrons["track_length_um"], bins=60)
    ax.set_xlabel("Длина трека, um")
    ax.set_ylabel("Число электронов")
    ax.set_title("Распределение длин треков вторичных электронов")
    ax.grid(True, alpha=0.3)
    plt.savefig(os.path.join(plots_dir, "electron_track_length_hist.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return electrons


def write_summary(summary_path, steps, tracks):
    proton_info = proton_summary(steps, CUBE_HALF_SIZE_UM)
    electrons = electron_tracks_for_tables(tracks)

    n_electrons_total = len(electrons)
    n_electrons_end_inside = int(electrons["end_inside_cube"].sum()) if not electrons.empty else 0
    n_electrons_end_outside = n_electrons_total - n_electrons_end_inside

    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"Всего шагов в steps.csv: {len(steps)}\n")
        f.write(f"Всего треков в tracks.csv: {len(tracks)}\n")
        f.write(f"Число вторичных электронных треков: {n_electrons_total}\n")
        f.write(f"Электронов, завершившихся внутри куба: {n_electrons_end_inside}\n")
        f.write(f"Электронов, завершившихся вне куба: {n_electrons_end_outside}\n")

        if proton_info is not None:
            f.write(f"Начальная энергия протона внутри куба, MeV: {proton_info['initial_ekin_MeV']:.6f}\n")
            f.write(f"Энергия протона в последней точке внутри куба, MeV: {proton_info['final_ekin_inside_cube_MeV']:.6f}\n")
            f.write(f"Длина трека протона внутри куба, um: {proton_info['track_length_inside_cube_um']:.6f}\n")
            f.write(f"Протон вышел из куба: {'да' if proton_info['proton_exited_cube'] else 'нет'}\n")
            f.write(f"Число шагов протона внутри куба: {proton_info['n_steps_inside_cube']}\n")
        else:
            f.write("Данные по первичному протону внутри куба не найдены.\n")


def main():
    if not os.path.exists(STEPS_CSV):
        print(f"Не найден файл: {STEPS_CSV}")
        return

    if not os.path.exists(TRACKS_CSV):
        print(f"Не найден файл: {TRACKS_CSV}")
        return

    steps = pd.read_csv(STEPS_CSV)
    tracks = pd.read_csv(TRACKS_CSV)

    track_lengths = compute_track_lengths(steps)
    tracks = tracks.merge(track_lengths, on=["event_id", "track_id"], how="left")
    tracks["track_length_um"] = tracks["track_length_um"].fillna(0.0)
    tracks = mark_end_inside_cube(tracks, CUBE_HALF_SIZE_UM)

    experiment_dir = create_unique_experiment_dir(RESULTS_DIR)
    plots_dir = os.path.join(experiment_dir, "plots")
    tables_dir = os.path.join(experiment_dir, "tables")

    ensure_dir(plots_dir)
    ensure_dir(tables_dir)

    shutil.copy2(STEPS_CSV, os.path.join(experiment_dir, "steps_used.csv"))
    shutil.copy2(TRACKS_CSV, os.path.join(experiment_dir, "tracks_used.csv"))

    proton_steps = plot_primary_proton_xz(steps, plots_dir)
    plot_primary_proton_rz(steps, plots_dir)
    plot_primary_proton_3d_png(steps, plots_dir)
    plot_primary_proton_3d_html(steps, plots_dir)
    plot_proton_energy_vs_z(steps, plots_dir)
    plot_proton_energy_vs_track_length(steps, plots_dir)

    birth_points = plot_electron_birth_points_xz(tracks, plots_dir)
    plot_electron_birth_points_yz(tracks, plots_dir)

    end_points = plot_electron_end_points_xz(tracks, plots_dir)
    plot_electron_end_points_yz(tracks, plots_dir)
    plot_electron_endpoints_3d_png(tracks, plots_dir)
    plot_electron_endpoints_3d_html(tracks, plots_dir)

    electrons_end_inside = plot_electron_final_energy_hist(tracks, plots_dir)
    all_electron_tracks = plot_electron_track_length_hist(tracks, plots_dir)

    if proton_steps is None:
        proton_steps = pd.DataFrame()
    if birth_points is None:
        birth_points = pd.DataFrame()
    if end_points is None:
        end_points = pd.DataFrame()
    if electrons_end_inside is None:
        electrons_end_inside = pd.DataFrame()
    if all_electron_tracks is None:
        all_electron_tracks = pd.DataFrame()

    save_csv_table(proton_steps, os.path.join(tables_dir, "primary_proton_steps_in_target.csv"))
    save_csv_table(birth_points, os.path.join(tables_dir, "secondary_electron_birth_points.csv"))
    save_csv_table(end_points, os.path.join(tables_dir, "secondary_electron_end_points.csv"))
    save_csv_table(all_electron_tracks, os.path.join(tables_dir, "secondary_electron_tracks.csv"))

    excel_tables = {
        "primary_proton_steps": proton_steps,
        "electron_birth_points": birth_points,
        "electron_end_points": end_points,
        "electron_tracks": all_electron_tracks,
    }
    save_excel_tables(os.path.join(experiment_dir, "results.xlsx"), excel_tables)

    write_summary(os.path.join(experiment_dir, "summary.txt"), steps, tracks)

    print("Готово.")
    print(f"Результаты сохранены в: {experiment_dir}")



if __name__ == "__main__":
    main()
