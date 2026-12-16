//! Small process helpers.
//!
//! On Windows every `Command` gets `CREATE_NO_WINDOW` so calling
//! `ssh-keygen` never flashes a console window.

use std::process::{Command, Output};

#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

pub fn command(program: &str) -> Command {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        let mut cmd = Command::new(program);
        cmd.creation_flags(CREATE_NO_WINDOW);
        cmd
    }
    #[cfg(not(windows))]
    {
        Command::new(program)
    }
}

pub fn run_captured(program: &str, args: &[String]) -> std::io::Result<Output> {
    command(program).args(args).output()
}
