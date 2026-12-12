import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';
import * as vscode from 'vscode';

let outputChannel: vscode.OutputChannel;

function configuration(): vscode.WorkspaceConfiguration {
    return vscode.workspace.getConfiguration('cuco');
}

function errorText(error: unknown): string {
    return error instanceof Error ? error.message : String(error);
}

function expandHome(value: string): string {
    if (value === '~') {
        return process.env.USERPROFILE || process.env.HOME || value;
    }
    if (value.startsWith('~/') || value.startsWith('~\\')) {
        const home = process.env.USERPROFILE || process.env.HOME;
        if (home) {
            return path.join(home, value.slice(2));
        }
    }
    return value;
}

function pythonExecutable(): string {
    const configured = configuration().get<string>('pythonPath', '').trim();
    if (configured) {
        return configured;
    }
    return process.platform === 'win32' ? 'python' : 'python3';
}

function isKernelRoot(candidate: string): boolean {
    return fs.existsSync(path.join(candidate, 'build.py')) &&
        fs.existsSync(path.join(candidate, 'sdk', 'include', 'cu', 'syscall.h'));
}

function kernelRoot(): string {
    const configured = configuration().get<string>('kernelRoot', '').trim();
    const candidates: string[] = [];
    if (configured) {
        candidates.push(path.resolve(expandHome(configured)));
    }
    if (process.env.CUKERNEL_ROOT) {
        candidates.push(path.resolve(expandHome(process.env.CUKERNEL_ROOT)));
    }
    const workspace = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    if (workspace) {
        candidates.push(workspace);
        candidates.push(path.resolve(workspace, '..', 'CuKernel'));
        candidates.push(path.resolve(workspace, '..', '..', 'CuKernel'));
    }
    for (const candidate of candidates) {
        if (isKernelRoot(candidate)) {
            return candidate;
        }
    }
    throw new Error(
        'CuKernel checkout not found. Set cuco.kernelRoot, set CUKERNEL_ROOT, ' +
        'or keep CuKernel as a sibling of this repository.'
    );
}

function modulesRoot(kernel: string): string {
    const configured = configuration().get<string>('modulesRoot', '').trim();
    if (configured) {
        return path.resolve(expandHome(configured));
    }
    const fromEnvironment = process.env.CUKERNEL_MODULES_ROOT || process.env.CUKO_MODULES_ROOT;
    if (fromEnvironment) {
        return path.resolve(expandHome(fromEnvironment));
    }
    return path.resolve(kernel, '..', 'CuKernel-Standard-Modules');
}

function cucoEnvironment(kernel: string): NodeJS.ProcessEnv {
    const toolsPath = path.join(kernel, 'tools');
    const pythonPath = [toolsPath, process.env.PYTHONPATH]
        .filter((item): item is string => Boolean(item))
        .join(path.delimiter);
    return {
        CUKERNEL_ROOT: kernel,
        PYTHONPATH: pythonPath
    };
}

function displayCommand(executable: string, args: readonly string[]): string {
    return [executable, ...args]
        .map((item) => item.includes(' ') ? `"${item}"` : item)
        .join(' ');
}

function runCommand(
    label: string,
    executable: string,
    args: readonly string[],
    cwd: string,
    extraEnvironment: NodeJS.ProcessEnv = {}
): Promise<number> {
    outputChannel.show(true);
    outputChannel.appendLine(`[${label}] ${cwd}> ${displayCommand(executable, args)}`);
    return new Promise<number>((resolve, reject) => {
        const child = spawn(executable, [...args], {
            cwd,
            env: { ...process.env, ...extraEnvironment },
            windowsHide: true
        });
        child.stdout.on('data', (chunk: Buffer | string) => {
            outputChannel.append(chunk.toString());
        });
        child.stderr.on('data', (chunk: Buffer | string) => {
            outputChannel.append(chunk.toString());
        });
        child.on('error', (error: Error) => {
            reject(new Error(`Could not start ${executable}: ${error.message}`));
        });
        child.on('close', (code: number | null) => {
            const status = code ?? 1;
            outputChannel.appendLine(`[${label}] exited with ${status}`);
            resolve(status);
        });
    });
}

function quoteForShell(value: string): string {
    if (process.platform === 'win32') {
        return `"${value.replace(/"/g, '""')}"`;
    }
    return `'${value.replace(/'/g, "'\\''")}'`;
}

async function buildKernel(): Promise<void> {
    const root = kernelRoot();
    const status = await runCommand(
        'Build Kernel',
        pythonExecutable(),
        ['build.py'],
        root,
        { CUKERNEL_ROOT: root }
    );
    if (status !== 0) {
        throw new Error(`Kernel build failed with exit code ${status}. See the CuCo Tools output.`);
    }
    void vscode.window.showInformationMessage('CuKernel build completed.');
}

async function buildModules(): Promise<void> {
    const kernel = kernelRoot();
    const modules = modulesRoot(kernel);
    const builder = path.join(modules, 'tools', 'build.py');
    if (!fs.existsSync(builder)) {
        throw new Error(
            `Standard modules build script not found at ${builder}. ` +
            'Set cuco.modulesRoot to the CuKernel-Standard-Modules checkout.'
        );
    }
    const arch = configuration().get<string>('qemuArch', 'amd64');
    const status = await runCommand(
        'Build Modules',
        pythonExecutable(),
        [
            builder,
            '--kernel', kernel,
            '--sdk', path.join(kernel, 'sdk'),
            '--out', path.join(modules, 'build'),
            '--arch', arch
        ],
        modules,
        { CUKERNEL_ROOT: kernel }
    );
    if (status !== 0) {
        throw new Error(`Module build failed with exit code ${status}. See the CuCo Tools output.`);
    }
    void vscode.window.showInformationMessage('Standard modules build completed.');
}

async function runQemu(): Promise<void> {
    const kernel = kernelRoot();
    const arch = configuration().get<string>('qemuArch', 'amd64');
    const args = ['build.py', '--run'];
    if (arch === 'aarch64') {
        args.push('--arch', 'aarch64');
    }
    const command = [pythonExecutable(), ...args].map(quoteForShell).join(' ');
    const terminal = vscode.window.createTerminal({
        name: `CuCo: QEMU (${arch})`,
        cwd: kernel,
        env: { ...process.env, CUKERNEL_ROOT: kernel }
    });
    terminal.show(true);
    terminal.sendText(command, true);
}

async function newCuPk(): Promise<void> {
    const folders = await vscode.window.showOpenDialog({
        canSelectFiles: false,
        canSelectFolders: true,
        canSelectMany: false,
        openLabel: 'Create CuPk here'
    });
    if (!folders || folders.length === 0) {
        return;
    }
    const parent = folders[0].fsPath;
    const name = await vscode.window.showInputBox({
        title: 'New CuPk',
        prompt: 'Package name (used for the manifest and installed member)',
        value: 'Hello',
        validateInput: (value: string) => /^[A-Za-z][A-Za-z0-9._-]*$/.test(value)
            ? undefined
            : 'Use a letter followed by letters, digits, dot, underscore or dash.'
    });
    if (!name) {
        return;
    }
    const version = await vscode.window.showInputBox({
        title: 'New CuPk',
        prompt: 'Package version',
        value: '1.0.0',
        validateInput: (value: string) => /^\d+\.\d+\.\d+$/.test(value)
            ? undefined
            : 'Use MAJOR.MINOR.PATCH.'
    });
    if (!version) {
        return;
    }
    const description = await vscode.window.showInputBox({
        title: 'New CuPk',
        prompt: 'One-line description',
        value: `${name} for CooperOS`
    });
    if (!description) {
        return;
    }

    const directory = path.join(parent, name);
    if (fs.existsSync(directory)) {
        throw new Error(`Refusing to overwrite existing path: ${directory}`);
    }
    await fs.promises.mkdir(directory);
    const manifest = {
        schema: 1,
        name,
        version,
        belonging: 'application',
        arch: 'all',
        description,
        rely: [],
        build: {
            directory: '.',
            command: 'build.cmd'
        },
        programs: [
            {
                source: `build/${name}.cuex`,
                member: `prog/${name}.cuex`,
                arch: 'x86_64'
            }
        ]
    };
    const manifestPath = path.join(directory, 'package.json');
    await fs.promises.writeFile(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
    const document = await vscode.workspace.openTextDocument(manifestPath);
    await vscode.window.showTextDocument(document);
    void vscode.window.showInformationMessage(`Created CuPk source package at ${directory}.`);
}

async function pickFile(kind: 'validate' | 'install'): Promise<string | undefined> {
    const options: vscode.OpenDialogOptions = kind === 'validate'
        ? {
            canSelectFiles: true,
            canSelectFolders: false,
            canSelectMany: false,
            openLabel: 'Validate',
            filters: {
                'CuCm or CuSh': ['cucm', 'cush'],
                'All files': ['*']
            }
        }
        : {
            canSelectFiles: true,
            canSelectFolders: false,
            canSelectMany: false,
            openLabel: 'Install',
            filters: {
                'CuPk package': ['cupk'],
                'All files': ['*']
            }
        };
    const selection = await vscode.window.showOpenDialog(options);
    return selection?.[0]?.fsPath;
}

async function validateCuCoFile(): Promise<void> {
    const target = await pickFile('validate');
    if (!target) {
        return;
    }
    const extension = path.extname(target).toLowerCase();
    const cucoArguments = extension === '.cush'
        ? ['-m', 'cuco', 'cush', 'check', target]
        : ['-m', 'cuco', 'cucm', 'inspect', target, '--json'];
    const root = kernelRoot();
    const status = await runCommand(
        'Validate',
        pythonExecutable(),
        cucoArguments,
        root,
        cucoEnvironment(root)
    );
    if (status !== 0) {
        throw new Error(`Validation failed with exit code ${status}. See the CuCo Tools output.`);
    }
    void vscode.window.showInformationMessage(`Validated ${path.basename(target)}.`);
}

async function installCuPk(): Promise<void> {
    const target = await pickFile('install');
    if (!target) {
        return;
    }
    const destinations = await vscode.window.showOpenDialog({
        canSelectFiles: false,
        canSelectFolders: true,
        canSelectMany: false,
        openLabel: 'Install here',
        title: 'Select the CooperOS root that receives software/application'
    });
    if (!destinations || destinations.length === 0) {
        return;
    }
    const destination = destinations[0].fsPath;
    const root = kernelRoot();
    const status = await runCommand(
        'Install CuPk',
        pythonExecutable(),
        ['-m', 'cuco', 'cup', 'install', target, '--root', destination],
        root,
        cucoEnvironment(root)
    );
    if (status !== 0) {
        throw new Error(`CuPk installation failed with exit code ${status}. See the CuCo Tools output.`);
    }
    void vscode.window.showInformationMessage(`Installed ${path.basename(target)}.`);
}

function register(
    context: vscode.ExtensionContext,
    command: string,
    handler: () => Promise<void>
): void {
    context.subscriptions.push(vscode.commands.registerCommand(command, async () => {
        try {
            await handler();
        } catch (error) {
            const message = errorText(error);
            outputChannel.appendLine(`[error] ${message}`);
            void vscode.window.showErrorMessage(`CuCo Tools: ${message}`);
        }
    }));
}

export function activate(context: vscode.ExtensionContext): void {
    outputChannel = vscode.window.createOutputChannel('CuCo Tools');
    context.subscriptions.push(outputChannel);

    register(context, 'cuco.buildKernel', buildKernel);
    register(context, 'cuco.buildModules', buildModules);
    register(context, 'cuco.runQemu', runQemu);
    register(context, 'cuco.newCuPk', newCuPk);
    register(context, 'cuco.validate', validateCuCoFile);
    register(context, 'cuco.installCuPk', installCuPk);

    outputChannel.appendLine('CuCo Tools 1.1.0 activated.');
}

export function deactivate(): void {
    outputChannel?.dispose();
}
