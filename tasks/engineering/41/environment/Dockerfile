# OFFLINE PREBUILT INSTANTIATION, not a full source rebuild.
# Import the release image archive before building. This exact archived main is
# linux/amd64, sha256:92638ead90ba32366879aa7e5b1ad07d9651a14aec33a3936aa82a42d4785cb6.
# It already contains EnergyPlus, native commit-baseline, private event service
# sources and the original /workspace inputs. No scientific assets are replaced.
# HISTORICAL_SOURCE_Dockerfile preserves the original task-root multistage recipe;
# its pinned Python IDs currently resolve to arm64 and cannot substantiate an
# offline amd64 compiler/runtime source rebuild. See OFFLINE_CONTEXT.json.
FROM cowork-offline:92638ead90ba32366879aa7e
