//! Small process helpers.
//!
//! On Windows every `Command` gets `CREATE_NO_WINDOW` so calling
//! `ssh-keygen` never flashes a console window.

use std::process::{Command, Output};

#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

pub fn command(program: &str) -> Command {
    let mut cmd = Command::new(program);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    cmd
}

pub fn run_captured(program: &str, args: &[String]) -> std::io::Result<Output> {
    command(program).args(args).output()
}
