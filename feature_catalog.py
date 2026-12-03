"""Behavior families beyond scalar parameter conversion.

Contracts carry an explicit public API, user-facing requirements, independent
black-box scenarios, and a catalog of intentionally faulty implementations.
"""
import random
from dataclasses import dataclass
@dataclass(frozen=True)
class Contract:
    slug: str
    symbol: str
    module: str
    anchor: str
    requirements: str
    implementation: str
    scenarios: tuple
    harness: str
    mutations: tuple
def catalog(seed):
    r=random.Random(seed)
    limit=r.choice([2,3,4])
    yield Contract("option-budget","BudgetCommand","feature_commands","Command",
        f"Subclass click.Command. Accept normal constructor arguments. Before invoking the callback, count explicitly supplied options among the command's parameters using Context.get_parameter_source and ParameterSource.COMMANDLINE. Reject more than {limit} distinct options with click.UsageError. Do not count arguments, defaults, environment values, or repeat occurrences of one option. Preserve normal parsing and help.",
        f"""import click
from click.core import ParameterSource
class BudgetCommand(click.Command):
    def invoke(self, ctx):
        count=sum(isinstance(p,click.Option) and ctx.get_parameter_source(p.name) is ParameterSource.COMMANDLINE for p in self.params)
        if count>{limit}: raise click.UsageError("option budget exceeded",ctx)
        return super().invoke(ctx)
""",
        ((["--a","1","--b","2"],0,"called"), (["--a","1","--a","2"],0,"called"), ([],0,"called"), (["--help"],0,"Usage:"), (["positional"],0,"called"), (["--a","1","--b","2","positional"],0,"called"), (["--a","1","--b","2","--c","3","--d","4","--e","5"],2,"option budget exceeded"), (["--a","1"]*5,0,"called"), (["--a","1","--b","2","--c","3"],0 if limit>=3 else 2,"called" if limit>=3 else "option budget exceeded"), (["--a","1","--b","2","--c","3","--d","4"],0 if limit>=4 else 2,"called" if limit>=4 else "option budget exceeded")),
        """@click.command(cls=API)
@click.option('--a',default='x')
@click.option('--b',envvar='TF_B')
@click.option('--c')
@click.option('--d')
@click.option('--e')
@click.argument('arg',required=False)
def cli(**kw): click.echo('called')
result=CliRunner().invoke(cli,args,env={'TF_B':'env'})
""",
        (("count>", "count<"),(" and ctx.get_parameter_source(p.name) is ParameterSource.COMMANDLINE","")))
    prefix=r.choice(["ops","dev","team"])
    yield Contract("namespaced-group","NamespaceGroup","feature_groups","Group",
        f"Subclass click.Group. A registered command can be invoked by its exact name or by the alias {prefix}-NAME, where NAME is its exact registered name. Exact registered names always take precedence over aliases. Unknown names remain unknown. Help lists only registered names. Preserve ordinary subcommand argument parsing.",
        f"""import click
class NamespaceGroup(click.Group):
    def get_command(self,ctx,cmd_name):
        cmd=super().get_command(ctx,cmd_name)
        if cmd is not None: return cmd
        if cmd_name.startswith({prefix+'-'!r}):
            return super().get_command(ctx,cmd_name[{len(prefix)+1}:])
        return None
""",
        ((["run"],0,"run"),([prefix+"-run"],0,"run"),([prefix+"-run","--name","alice"],0,"alice"),([prefix+"-stop"],0,"literal"),(["stop"],0,"stop"),(["missing"],2,"No such command"),([prefix+"-missing"],2,"No such command"),(["--help"],0,"Commands:")),
        f"""@click.group(cls=API)
def cli(): pass
@cli.command()
@click.option('--name',default='run')
def run(name): click.echo(name)
@cli.command()
def stop(): click.echo('stop')
@cli.command({prefix+'-stop'!r})
def literal(): click.echo('literal')
result=CliRunner().invoke(cli,args)
""",
        (("if cmd is not None: return cmd","if False: return cmd"),("if cmd_name.startswith","if not cmd_name.startswith")))
    yield Contract("context-scope","scoped_meta","feature_context","Context",
        "Implement scoped_meta(ctx, updates) as a context manager. Temporarily overlay the given mapping onto ctx.meta, yielding the same mapping object ctx.meta. On exit restore the original values or remove previously missing updated keys, even if the body raises. Preserve unrelated changes. Nested overlays must restore in stack order. Accept empty updates.",
        """from contextlib import contextmanager
@contextmanager
def scoped_meta(ctx,updates):
    meta=ctx.meta
    missing=object()
    old={k:meta.get(k,missing) for k in updates}
    meta.update(updates)
    try:
        yield meta
    finally:
        for k,v in old.items():
            if v is missing: meta.pop(k,None)
            else: meta[k]=v
""",
        ((["existing"],0,"ok"),(["missing"],0,"ok"),(["nested"],0,"ok"),(["exception"],0,"ok"),(["unrelated"],0,"ok"),(["empty"],0,"ok")),
        """@click.command()
@click.argument('case')
def cli(case):
    ctx=click.get_current_context()
    ctx.meta['key']='original'
    if case=='existing':
        with API(ctx,{'key':'new'}) as m:
            assert m is ctx.meta and m['key']=='new'
        assert ctx.meta['key']=='original'
    elif case=='missing':
        with API(ctx,{'new':None}): assert 'new' in ctx.meta
        assert 'new' not in ctx.meta
    elif case=='nested':
        with API(ctx,{'key':1}):
            with API(ctx,{'key':2}): assert ctx.meta['key']==2
            assert ctx.meta['key']==1
        assert ctx.meta['key']=='original'
    elif case=='exception':
        try:
            with API(ctx,{'key':1,'new':2}): raise ValueError()
        except ValueError: pass
        assert ctx.meta=={'key':'original'}
    elif case=='unrelated':
        with API(ctx,{'key':1}): ctx.meta['unrelated']=2
        assert ctx.meta=={'key':'original','unrelated':2}
    else:
        with API(ctx,{}): assert ctx.meta=={'key':'original'}
    click.echo('ok')
result=CliRunner().invoke(cli,args)
""",
        (("else: meta[k]=v","else: pass"),("if v is missing: meta.pop(k,None)","if v is missing: pass")))
    yield Contract("option-dependency","DependentCommand","feature_dependencies","Command",
        "Subclass click.Command. Constructor accepts requires mapping of option parameter names to iterables of required option parameter names (default empty). Before the callback, if an option is explicitly supplied on the command line, all its dependencies must also be explicitly supplied on the command line; otherwise raise UsageError naming the missing dependency. Defaults and environment values do not satisfy dependencies. Do not change help or arguments. Multiple dependencies and transitive dependencies must be checked.",
        """import click
from click.core import ParameterSource
class DependentCommand(click.Command):
    def __init__(self,*args,requires=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.requires={k:tuple(v) for k,v in (requires or {}).items()}
    def invoke(self,ctx):
        explicit=lambda k: ctx.get_parameter_source(k) is ParameterSource.COMMANDLINE
        for trigger,deps in self.requires.items():
            if explicit(trigger):
                for dep in deps:
                    if not explicit(dep): raise click.UsageError(f"missing dependency: {dep}",ctx)
        return super().invoke(ctx)
""",
        (([],0,"ok"),(["--publish"],2,"token"),(["--publish","--token","x"],2,"target"),(["--publish","--token","x","--target","y"],0,"ok"),(["--token","x"],0,"ok"),(["--target","y"],0,"ok"),(["--release"],2,"publish"),(["--release","--publish","--token","x","--target","y"],0,"ok"),(["--help"],0,"Usage:")),
        """@click.command(cls=API,requires={'publish':('token','target'),'release':('publish',)})
@click.option('--publish',is_flag=True)
@click.option('--release',is_flag=True)
@click.option('--token',default='default')
@click.option('--target',envvar='TF_TARGET')
def cli(**kw): click.echo('ok')
result=CliRunner().invoke(cli,args,env={'TF_TARGET':'env'})
""",
        (("if not explicit(dep):","if False:"),("for dep in deps:","for dep in deps[:1]:")))
    sep=r.choice([",",";","|"])
    yield Contract("delimited","DelimitedValues","feature_types","ParamType",
        f"Subclass click.ParamType with no required constructor arguments. Split string input on {sep!r}, trim each field, reject empty fields and non-string inputs using self.fail, and return a tuple of strings. Invalid options produce ordinary Click usage errors.",
        f"""import click
class DelimitedValues(click.ParamType):
    name='delimited'
    def convert(self,value,param,ctx):
        if not isinstance(value,str): self.fail('expected string',param,ctx)
        parts=tuple(x.strip() for x in value.split({sep!r}))
        if not all(parts): self.fail('empty field',param,ctx)
        return parts
""",
        ((["--value",f"a{sep} b"],0,"('a', 'b')"),(["--value","single"],0,"('single',)"),(["--value",f"a{sep}"],2,"Invalid value"),(["--value",f"{sep}a"],2,"Invalid value"),(["--value",""],2,"Invalid value"),(["--value",f" a {sep} b "],0,"('a', 'b')"),(["--value",f"a{sep}{sep}b"],2,"Invalid value")),
        """@click.command()
@click.option('--value',type=API(),required=True)
def cli(value): click.echo(repr(value))
result=CliRunner().invoke(cli,args)
""",
        (("x.strip()","x"),("if not all(parts):","if False:")))
def test_source(c):
    import textwrap
    code=f"""import click
import pytest
from click.testing import CliRunner
CASES={c.scenarios!r}
@pytest.mark.parametrize('args,exit_code,output',CASES,ids=[f'case-{{i:02d}}' for i in range(len(CASES))])
def test_behavior(args,exit_code,output):
    from click.{c.module} import {c.symbol} as API
{textwrap.indent(c.harness,'    ')}
    assert result.exit_code==exit_code, (result.output,result.exception)
    assert output in result.output
    if exit_code==2: assert 'Error:' in result.output
    if exit_code==2 and {c.slug!r} in ('option-budget','option-dependency'): assert 'called' not in result.output.splitlines() and 'ok' not in result.output.splitlines()
    if {c.slug!r}=='namespaced-group' and args==['--help']:
        assert not any(line.strip().split()[:1]==[{c.scenarios[1][0][0]!r}] for line in result.output.splitlines())
"""
    if c.slug=='delimited':
        code += '\ndef test_non_string():\n    from click.feature_types import DelimitedValues\n    with pytest.raises(click.BadParameter): DelimitedValues().convert(123,None,None)\n'
    return code
