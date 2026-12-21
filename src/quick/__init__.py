from worlds import LauncherComponents as Launcher


def open_patch(patch, connect):
    import logging

    import Launcher

    _, component = Launcher.identify(patch)
    if component is None:
        logging.warning(f"unable to identify component for {patch}")
        return
    try:
        Launcher.run_component(component, patch, "--connect", connect)
    except TypeError:
        try:
            Launcher.run_component(component)
        except Exception as e:
            raise e from None


def run_server(multidata, host, port):
    import Launcher

    _, component = Launcher.identify("Host")
    assert component is not None
    Launcher.run_component(component, multidata, "--host", host, "--port", str(port))


def setup_and_start_multiworld(*args):
    import atexit
    import logging
    import socket
    import time
    import zipfile
    from multiprocessing import Process as Subprocess

    import Generate
    import Main
    import Utils
    from settings import get_settings

    Utils.init_logging("AP-Quick")

    confirmation = atexit.register(input, "Press enter to close.")

    server = "localhost"
    port = get_settings().server_options.as_dict()["port"]
    connect = f"{server}:{port}"

    # Try to fail fast before generating the multi
    test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if test_socket.connect_ex((server, port)) == 0:
        logging.error("A server is already running at %s. Multiworld was not generated.", connect)
        return

    args, seed = Generate.main(Generate.mystery_argparse([]))
    multiworld = Main.main(args, seed)

    zip_file_name = Utils.output_path(f"AP_{multiworld.seed_name}.zip")
    patch_files: list[str] = []
    with zipfile.ZipFile(zip_file_name) as zip_file:
        for file in zip_file.filelist:
            if not file.filename.startswith(f"AP_{multiworld.seed_name}_P"):
                continue
            zip_file.extract(file, Utils.output_path())
            patch_files.append(Utils.output_path(file.filename))

    server_process = Subprocess(target=run_server, args=(zip_file_name, server, port))
    server_process.start()

    # Wait for the server to actually start. If it fails but the server process doesn't die, err
    # toward letting the player run the clients anyway.
    for i in range(15):
        if not server_process.is_alive():
            logging.error("Server could not start. Clients were not started.")
            return
        if test_socket.connect_ex((server, port)) == 0:
            break
        logging.info("Failed connection attempt %s", i + 1)
        time.sleep(1)
    del test_socket

    subprocesses: list[Subprocess] = []
    for patch_file in patch_files:
        subprocess = Subprocess(target=open_patch, args=(patch_file, connect), daemon=True)
        subprocess.start()
        subprocesses.append(subprocess)

    atexit.unregister(confirmation)
    server_process.join()


def launch(*args):
    import Launcher
    import Utils

    if Utils.is_kivy_running():
        launcher = Launcher.get_exe("Launcher")
        assert launcher is not None
        Launcher.launch((*launcher, "AP-Quick", *args), in_terminal=True)
    else:
        setup_and_start_multiworld(*args)


Launcher.components.append(
    Launcher.Component(
        "AP-Quick",
        func=launch,
        component_type=Launcher.Type.TOOL,
        description="Quickly generate, host, and open clients for a local game.",
    )
)
