#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod agent_loop;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod agent_prompt;
mod agent_serve;
#[cfg(test)]
mod agent_watch;
mod answer_plan;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod anthropic_model;
mod artifact;
mod audit;
mod auto_checks;
mod classify;
mod cli;
mod commands;
mod compose_answer;
mod config;
mod data_profile;
mod group_guard;
mod hash;
mod interactive;
mod l5geo;
mod llm;
#[cfg(test)]
mod model_fake;
mod model_timing;
mod next_companion;
#[cfg_attr(not(test), allow(dead_code))]
// numbers quoted from archived documents: the check and its tests only, no page reads it yet
mod next_docquote;
mod next_docsources;
#[cfg(test)]
mod next_drive;
#[allow(dead_code)]
// no page reads its facts through it until the leaf nodes land (runtime/nodes); dropped when next_visual::call reaches it
mod next_facts;
mod next_flow;
mod next_gate;
mod next_knowledge;
#[allow(dead_code)]
// no panel is drawn through it until the first leaf nodes land (runtime/nodes); dropped when next_visual::call reaches it
mod next_leaf;
#[allow(dead_code)]
// no page node prints through it until the page nodes land; dropped when they do
mod next_ledger;
#[allow(dead_code)]
// no page node is registered until the page nodes land; dropped when next_visual::call reaches the registry
mod next_nodes;
mod next_pack;
mod next_page;
mod next_params;
#[allow(dead_code)]
// the page spec's renderer and visual door land with the page nodes; dropped when next_visual::call draws a page
mod next_render;
mod next_run;
mod next_sayings;
mod next_serve;
mod next_targets;
mod next_tree;
mod next_tree_gen;
mod next_visual;
mod number_audit;
#[cfg(test)]
mod openai_model;
mod output;
mod pi;
mod prompt;
mod recipes;
mod repeat_failure;
mod runtime;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod session_store;
mod shape_registry;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod staging;
mod step_lines;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod tool_host;
mod tool_registry;
#[allow(dead_code)]
// 1011ak 9a: used by the Rust agent child (the default runtime); unused parts are trimmed later
mod tool_schema;
mod verify;

use anyhow::Result;
use clap::Parser;
use cli::{Cli, Commands};

#[tokio::main]
async fn main() -> Result<()> {
    // The Rust agent (the default; NEWSROOM_AGENT=pi selects Pi): the child of a run reads no configuration, `.env` file or key (1011ak 9a).
    if agent_loop::agent_rust_enabled() {
        let mut args = std::env::args().skip(1);
        if args.next().as_deref() == Some(agent_serve::SERVE_ARG) {
            return agent_serve::serve(args.collect()).await;
        }
        // gate A (the real model, see agent_serve::real_enabled): the parent reads the configuration as on the Pi path, to hand the key over;
        // a stand-in run reads none
        if agent_serve::real_enabled() {
            config::load_project_env()?;
        }
    } else {
        config::load_project_env()?;
    }
    let args = match cli::launch(std::env::args_os().collect()) {
        cli::Launch::Parse(args) => args,
        cli::Launch::Done(code) => std::process::exit(code),
    };
    let cli = Cli::parse_from(args);
    group_guard::startup_check()?;
    if let Some(note) = group_guard::startup_hint() {
        eprintln!("{note}");
    }
    let command_name: &'static str = match &cli.command {
        Some(Commands::Doctor(_)) => "doctor",
        Some(Commands::Ask(_)) => "ask",
        Some(Commands::Investigate(_)) => "investigate",
        Some(Commands::Continue(_)) => "continue",
        Some(Commands::Inspect(_)) => "inspect",
        Some(Commands::Verify(_)) => "verify",
        Some(Commands::Review(_)) => "review",
        Some(Commands::Login(_)) => "login",
        None => "interactive",
    };
    group_guard::enter_command(command_name, cli::group_of(command_name));
    if agent_loop::agent_rust_enabled() {
        std::env::set_var(agent_serve::COMMAND_ENV, command_name);
    }

    let result = match cli.command {
        Some(Commands::Doctor(args)) => commands::doctor::run(args).await,
        Some(Commands::Ask(args)) => commands::ask::run(args).await,
        Some(Commands::Investigate(args)) => commands::investigate::run(args).await,
        Some(Commands::Continue(args)) => commands::continue_investigation::run(args).await,
        Some(Commands::Inspect(args)) => commands::inspect::run(args).await,
        Some(Commands::Verify(args)) => commands::verify::run(args).await,
        Some(Commands::Review(args)) => commands::review::run(args).await,
        Some(Commands::Login(args)) => commands::login::run(args).await,
        None => interactive::run().await,
    };
    // A SIGTERM or SIGHUP that stopped a run: the command has written its failure record by now; die by that signal.
    pi::die_if_terminated();
    result
}
